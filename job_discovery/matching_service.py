from django.db import IntegrityError, connection, transaction
from django.db.models import Q
from django.utils import timezone

from profiles.models import JobSearchProfile

from .matching import calculate_job_match
from .models import JobListing, ProfileJobMatch
def get_active_profiles():
    """
    Return active profiles with all matching preferences preloaded.
    """

    return JobSearchProfile.objects.filter(
        is_active=True
    ).prefetch_related(
        "skills",
        "keywords",
        "job_titles",
        "locations",
        "career_fields",
    )


def get_active_jobs():
    """
    Return all active job listings.
    """

    return JobListing.objects.filter(
        is_active=True
    )


def calculate_all_matches():

    profiles = get_active_profiles()
    jobs = get_active_jobs()

    matching_results = []

    for profile in profiles:

        for job in jobs:

            result = calculate_job_match(
                profile,
                job,
            )

            if result["matched"]:

                matching_results.append({
                    "profile": profile,
                    "job": job,
                    "score": result["score"],
                    "reasons": result["reasons"],
                })

    return matching_results



def save_new_matches(matching_results):

    if not matching_results:
        return 0

    created_count = 0
    batch_size = 1000
    processed_pairs = set()

    unique_results = []

    for result in matching_results:

        pair = (
            result["profile"].id,
            result["job"].id,
        )

        if pair in processed_pairs:
            continue

        processed_pairs.add(pair)
        unique_results.append(result)

    for start in range(0, len(unique_results), batch_size):

        batch = unique_results[start:start + batch_size]

        profile_job_pairs = {
            (
                result["profile"].id,
                result["job"].id,
            )
            for result in batch
        }

        pair_conditions = Q()

        for profile_id, job_id in profile_job_pairs:
            pair_conditions |= Q(
                profile_id=profile_id,
                job_listing_id=job_id,
            )

        existing_pairs = set(
            ProfileJobMatch.objects.filter(
                pair_conditions
            ).values_list(
                "profile_id",
                "job_listing_id",
            )
        )

        new_matches = [
            ProfileJobMatch(
                profile_id=result["profile"].id,
                job_listing_id=result["job"].id,
                match_score=result["score"],
                match_reasons=result["reasons"],
                status="NEW",
            )
            for result in batch
            if (
                result["profile"].id,
                result["job"].id,
            ) not in existing_pairs
        ]

        if not new_matches:
            continue

        try:
            with transaction.atomic():

                ProfileJobMatch.objects.bulk_create(
                    new_matches,
                    batch_size=batch_size,
                )

                created_count += len(new_matches)

        except IntegrityError:

            for match in new_matches:

                _, created = ProfileJobMatch.objects.get_or_create(
                    profile_id=match.profile_id,
                    job_listing_id=match.job_listing_id,
                    defaults={
                        "match_score": match.match_score,
                        "match_reasons": match.match_reasons,
                        "status": match.status,
                    },
                )

                if created:
                    created_count += 1

    return created_count




def update_existing_matches(matching_results):

    if not matching_results:
        return 0

    updated_count = 0
    batch_size = 1000

    # Step 1: Process matching results in batches.
    for start in range(0, len(matching_results), batch_size):

        batch = matching_results[start:start + batch_size]

        profile_job_pairs = {
            (
                result["profile"].id,
                result["job"].id,
            )
            for result in batch
        }

        # Step 2: Fetch exact profile-job combinations.
        pair_conditions = Q()

        for profile_id, job_id in profile_job_pairs:
            pair_conditions |= Q(
                profile_id=profile_id,
                job_listing_id=job_id,
            )

        existing_matches = ProfileJobMatch.objects.filter(
            pair_conditions
        )

        # Step 3: Create a lookup for existing matches.
        match_lookup = {
            (match.profile_id, match.job_listing_id): match
            for match in existing_matches
        }

        # Step 4: Update matching records in memory.
        updated_matches = []
        current_time = timezone.now()

        for result in batch:

            key = (
                result["profile"].id,
                result["job"].id,
            )

            match = match_lookup.get(key)

            if match is None:
                continue

            match.match_score = result["score"]
            match.match_reasons = result["reasons"]
            match.is_eligible = True
            match.calculated_at = current_time

            updated_matches.append(match)

        # Step 5: Save this batch immediately.
        if updated_matches:

            batch_updated_count = ProfileJobMatch.objects.bulk_update(
                updated_matches,
                [
                    "match_score",
                    "match_reasons",
                    "is_eligible",
                    "calculated_at",
                ],
                batch_size=1000,
            )

            updated_count += batch_updated_count

    return updated_count

def mark_ineligible_matches():

    updated_count = 0
    batch_size = 500

    # Step 1: Handle inactive profiles and jobs.
    inactive_matches = ProfileJobMatch.objects.filter(
        is_eligible=True,
    ).filter(
        Q(profile__is_active=False)
        | Q(job_listing__is_active=False)
    )

    updated_count = inactive_matches.update(
        is_eligible=False,
        calculated_at=timezone.now(),
    )

    # Step 2: Fetch active matches in smaller batches.
    existing_matches = ProfileJobMatch.objects.filter(
        is_eligible=True,
        profile__is_active=True,
        job_listing__is_active=True,
    ).select_related(
        "profile",
        "job_listing",
    ).prefetch_related(
        "profile__skills",
        "profile__keywords",
        "profile__job_titles",
        "profile__locations",
        "profile__career_fields",
    ).iterator(
        chunk_size=batch_size,
    )

    # Step 3: Collect rejected matches.
    rejected_matches = []

    for match in existing_matches:

        result = calculate_job_match(
            match.profile,
            match.job_listing,
        )

        if result["matched"]:
            continue

        match.is_eligible = False
        match.calculated_at = timezone.now()

        rejected_matches.append(match)

        # Step 4: Update rejected matches in batches.
        if len(rejected_matches) >= batch_size:

            ProfileJobMatch.objects.bulk_update(
                rejected_matches,
                ["is_eligible", "calculated_at"],
                batch_size=batch_size,
            )

            updated_count += len(rejected_matches)
            rejected_matches.clear()

    # Step 5: Update any remaining rejected matches.
    if rejected_matches:

        ProfileJobMatch.objects.bulk_update(
            rejected_matches,
            ["is_eligible", "calculated_at"],
            batch_size=batch_size,
        )

        updated_count += len(rejected_matches)

    return updated_count


@transaction.atomic
def run_matching():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_xact_lock(%s, %s)",
            [834721, 1],
        )

    # Step 1: Calculate all accepted matches.
    matching_results = calculate_all_matches()

    # Step 2: Update existing matching records.
    updated_count = update_existing_matches(
        matching_results
    )

    # Step 3: Create records for new matches.
    created_count = save_new_matches(
        matching_results
    )

    # Step 4: Mark previously accepted but now rejected
    # matches as ineligible.
    ineligible_count = mark_ineligible_matches()

    return {
        "total_matches": len(matching_results),
        "created": created_count,
        "updated": updated_count,
        "became_ineligible": ineligible_count,
    }
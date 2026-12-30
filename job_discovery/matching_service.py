
from profiles.models import JobSearchProfile

from .models import JobListing,ProfileJobMatch
from .matching import calculate_job_match
from django.db.models import Q

from django.db import transaction
from django.utils import timezone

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

    created_count = 0

    for result in matching_results:

        match, created = ProfileJobMatch.objects.get_or_create(
            profile=result["profile"],
            job_listing=result["job"],
            defaults={
                "match_score": result["score"],
                "match_reasons": result["reasons"],
                "status": "NEW",
            },
        )

        if created:
            created_count += 1

    return created_count

def update_existing_matches(matching_results):

    if not matching_results:
        return 0

    updated_matches = []

    # Step 1: Process matching results in batches.
    batch_size = 1000

    for start in range(0, len(matching_results), batch_size):

        batch = matching_results[start:start + batch_size]

        profile_job_pairs = {
            (
                result["profile"].id,
                result["job"].id,
            )
            for result in batch
        }

        # Step 2: Fetch only exact profile-job combinations.
        pair_conditions = Q()

        for profile_id, job_id in profile_job_pairs:
            pair_conditions |= Q(
                profile_id=profile_id,
                job_listing_id=job_id,
            )

        existing_matches = ProfileJobMatch.objects.filter(
            pair_conditions
        )

        # Step 3: Create lookup using exact profile-job pairs.
        match_lookup = {
            (match.profile_id, match.job_listing_id): match
            for match in existing_matches
        }

        # Step 4: Update matching records in memory.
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
            match.calculated_at = timezone.now()

            updated_matches.append(match)

    # Step 5: Save all updated records in batches.
    if updated_matches:

        ProfileJobMatch.objects.bulk_update(
            updated_matches,
            [
                "match_score",
                "match_reasons",
                "is_eligible",
                "calculated_at",
            ],
            batch_size=1000,
        )

    return len(updated_matches)

def mark_ineligible_matches():

    updated_count = 0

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


    # Step 2: Check active profile and job combinations.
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
    )

    for match in existing_matches:

        result = calculate_job_match(
            match.profile,
            match.job_listing,
        )

        if result["matched"]:
            continue

        match.is_eligible = False
        match.calculated_at = timezone.now()

        match.save(
            update_fields=[
                "is_eligible",
                "calculated_at",
            ]
        )

        updated_count += 1

    return updated_count

@transaction.atomic
def run_matching():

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
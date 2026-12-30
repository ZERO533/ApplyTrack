
from profiles.models import JobSearchProfile

from .models import JobListing,ProfileJobMatch
from .matching import calculate_job_match
from django.db.models import Q

from django.db import transaction
from django.utils import timezone

def get_active_profiles():
    """
    Return all active job-search profiles.
    """

    return JobSearchProfile.objects.filter(
        is_active=True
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

    profile_ids = {
        result["profile"].id
        for result in matching_results
    }

    job_ids = {
        result["job"].id
        for result in matching_results
    }

    existing_matches = ProfileJobMatch.objects.filter(
        profile_id__in=profile_ids,
        job_listing_id__in=job_ids,
    )

    match_lookup = {
        (match.profile_id, match.job_listing_id): match
        for match in existing_matches
    }

    updated_matches = []

    for result in matching_results:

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

    for match in inactive_matches:

        match.is_eligible = False

        match.save(
            update_fields=[
                "is_eligible",
                "calculated_at",
            ]
        )

        updated_count += 1

    # Step 2: Check active profile and job combinations.
    profiles = get_active_profiles()
    jobs = get_active_jobs()

    for profile in profiles:

        for job in jobs:

            result = calculate_job_match(
                profile,
                job,
            )

            if result["matched"]:
                continue

            match = ProfileJobMatch.objects.filter(
                profile=profile,
                job_listing=job,
                is_eligible=True,
            ).first()

            if match is None:
                continue

            match.is_eligible = False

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
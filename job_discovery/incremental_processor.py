
from django.utils import timezone

from profiles.models import JobSearchProfile

from .matching import calculate_job_match
from .matching_service import (
    get_active_jobs,
    get_active_profiles,
    save_new_matches,
    update_existing_matches,
)
from .models import (
    PendingJobMatch,
    PendingProfileMatch,
    ProfileJobMatch,
)


def process_profile_job_batch(profile, jobs):
    """
    Process one profile against a batch of jobs.
    """

    if not jobs:
        return {
            "created": 0,
            "updated": 0,
            "became_ineligible": 0,
        }

    matching_results = []
    matched_job_ids = set()

    # Step 1: Calculate matches.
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

            matched_job_ids.add(job.id)

    # Step 2: Update existing matches.
    updated_count = update_existing_matches(
        matching_results
    )

    # Step 3: Create new matches.
    created_count = save_new_matches(
        matching_results
    )

    # Step 4: Find existing matches that no longer match.
    unmatched_matches = ProfileJobMatch.objects.filter(
        profile_id=profile.id,
        job_listing_id__in=[
            job.id for job in jobs
        ],
        is_eligible=True,
    ).exclude(
        job_listing_id__in=matched_job_ids
    )

    # Step 5: Mark them as ineligible.
    ineligible_count = unmatched_matches.update(
        is_eligible=False,
        calculated_at=timezone.now(),
    )

    return {
        "created": created_count,
        "updated": updated_count,
        "became_ineligible": ineligible_count,
    }


def process_job_profile_batch(job, profiles):
    """
    Process one job against a batch of profiles.
    """

    if not profiles:
        return {
            "created": 0,
            "updated": 0,
            "became_ineligible": 0,
        }

    matching_results = []
    matched_profile_ids = set()

    # Step 1: Calculate matches.
    for profile in profiles:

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

            matched_profile_ids.add(profile.id)

    # Step 2: Update existing matches.
    updated_count = update_existing_matches(
        matching_results
    )

    # Step 3: Create new matches.
    created_count = save_new_matches(
        matching_results
    )

    # Step 4: Find existing matches that no longer match.
    unmatched_matches = ProfileJobMatch.objects.filter(
        job_listing_id=job.id,
        profile_id__in=[
            profile.id for profile in profiles
        ],
        is_eligible=True,
    ).exclude(
        profile_id__in=matched_profile_ids
    )

    # Step 5: Mark them as ineligible.
    ineligible_count = unmatched_matches.update(
        is_eligible=False,
        calculated_at=timezone.now(),
    )

    return {
        "created": created_count,
        "updated": updated_count,
        "became_ineligible": ineligible_count,
    }


def mark_profile_matches_ineligible(profile_id):
    """
    Mark all existing matches of an inactive profile
    as ineligible.
    """

    return ProfileJobMatch.objects.filter(
        profile_id=profile_id,
        is_eligible=True,
    ).update(
        is_eligible=False,
        calculated_at=timezone.now(),
    )


def mark_job_matches_ineligible(job_id):
    """
    Mark all existing matches of an inactive job
    as ineligible.
    """

    return ProfileJobMatch.objects.filter(
        job_listing_id=job_id,
        is_eligible=True,
    ).update(
        is_eligible=False,
        calculated_at=timezone.now(),
    )


def process_profile(profile_id, batch_size):
    """
    Process one changed profile against active jobs.
    """

    profile = JobSearchProfile.objects.filter(
        pk=profile_id,
    ).prefetch_related(
        "skills",
        "keywords",
        "job_titles",
        "locations",
        "career_fields",
    ).first()

    if profile is None:
        return {
            "created": 0,
            "updated": 0,
            "became_ineligible": 0,
        }

    if not profile.is_active:
        return {
            "created": 0,
            "updated": 0,
            "became_ineligible":
                mark_profile_matches_ineligible(profile_id),
        }

    totals = {
        "created": 0,
        "updated": 0,
        "became_ineligible": 0,
    }

    jobs = get_active_jobs().iterator(
        chunk_size=batch_size,
    )

    job_batch = []

    # Process jobs in limited batches.
    for job in jobs:

        job_batch.append(job)

        if len(job_batch) >= batch_size:

            result = process_profile_job_batch(
                profile,
                job_batch,
            )

            for key in totals:
                totals[key] += result[key]

            job_batch.clear()

    # Process the remaining jobs.
    if job_batch:

        result = process_profile_job_batch(
            profile,
            job_batch,
        )

        for key in totals:
            totals[key] += result[key]

    return totals


def process_job(job_id, batch_size):
    """
    Process one changed job against active profiles.
    """

    from .models import JobListing

    job = JobListing.objects.filter(
        pk=job_id,
    ).first()

    if job is None:
        return {
            "created": 0,
            "updated": 0,
            "became_ineligible": 0,
        }

    if not job.is_active:
        return {
            "created": 0,
            "updated": 0,
            "became_ineligible":
                mark_job_matches_ineligible(job_id),
        }

    totals = {
        "created": 0,
        "updated": 0,
        "became_ineligible": 0,
    }

    profiles = get_active_profiles().iterator(
        chunk_size=batch_size,
    )

    profile_batch = []

    # Process profiles in limited batches.
    for profile in profiles:

        profile_batch.append(profile)

        if len(profile_batch) >= batch_size:

            result = process_job_profile_batch(
                job,
                profile_batch,
            )

            for key in totals:
                totals[key] += result[key]

            profile_batch.clear()

    # Process the remaining profiles.
    if profile_batch:

        result = process_job_profile_batch(
            job,
            profile_batch,
        )

        for key in totals:
            totals[key] += result[key]

    return totals


def process_pending_matches(batch_size=100, max_items=100):
    """
    Process pending profile and job changes.

    A pending record is deleted only if its generation
    has not changed during processing.
    """

    totals = {
        "profiles_processed": 0,
        "jobs_processed": 0,
        "created": 0,
        "updated": 0,
        "became_ineligible": 0,
    }

    # Step 1: Capture pending profile records.
    pending_profiles = list(
        PendingProfileMatch.objects.order_by(
            "id",
        ).values_list(
            "id",
            "profile_id",
            "generation",
        )[:max_items]
    )

    # Step 2: Process pending profiles.
    for pending_id, profile_id, generation in pending_profiles:

        result = process_profile(
            profile_id,
            batch_size,
        )

        totals["profiles_processed"] += 1

        for key in (
            "created",
            "updated",
            "became_ineligible",
        ):
            totals[key] += result[key]

        # Delete only if the generation is unchanged.
        PendingProfileMatch.objects.filter(
            pk=pending_id,
            generation=generation,
        ).delete()

    # Step 3: Capture pending job records.
    pending_jobs = list(
        PendingJobMatch.objects.order_by(
            "id",
        ).values_list(
            "id",
            "job_listing_id",
            "generation",
        )[:max_items]
    )

    # Step 4: Process pending jobs.
    for pending_id, job_id, generation in pending_jobs:

        result = process_job(
            job_id,
            batch_size,
        )

        totals["jobs_processed"] += 1

        for key in (
            "created",
            "updated",
            "became_ineligible",
        ):
            totals[key] += result[key]

        # Delete only if the generation is unchanged.
        PendingJobMatch.objects.filter(
            pk=pending_id,
            generation=generation,
        ).delete()

    return totals

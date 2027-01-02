
from django.db import transaction
from django.db.models import F,Q
from django.utils import timezone

from .models import PendingProfileMatch, PendingJobMatch

import uuid

from datetime import timedelta


@transaction.atomic
def queue_profile(profile_id):
    pending, created = PendingProfileMatch.objects.get_or_create(
        profile_id=profile_id,
        defaults={"generation": 1},
    )

    if not created:
        PendingProfileMatch.objects.filter(
            pk=pending.pk
        ).update(
            generation=F("generation") + 1,
            updated_at=timezone.now(),
        )


@transaction.atomic
def queue_job(job_listing_id):
    pending, created = PendingJobMatch.objects.get_or_create(
        job_listing_id=job_listing_id,
        defaults={"generation": 1},
    )

    if not created:
        PendingJobMatch.objects.filter(
            pk=pending.pk
        ).update(
            generation=F("generation") + 1,
            updated_at=timezone.now(),
        )


def claim_pending_profiles(limit=100, lease_seconds=300):
    now = timezone.now()
    expiry_time = now - timedelta(seconds=lease_seconds)

    claimed_profiles = []

    with transaction.atomic():
        pending_profiles = (
            PendingProfileMatch.objects
            .select_for_update(skip_locked=True)
            .filter(
                Q(claimed_at__isnull=True)
                | Q(claimed_at__lt=expiry_time)
            )
            .order_by("id")[:limit]
        )

        for pending in pending_profiles:
            token = uuid.uuid4()

            pending.claimed_at = now
            pending.claim_token = token

            claimed_profiles.append({
                "id": pending.id,
                "profile_id": pending.profile_id,
                "generation": pending.generation,
                "claim_token": token,
            })

        PendingProfileMatch.objects.bulk_update(
            list(pending_profiles),
            ["claimed_at", "claim_token"],
        )

    return claimed_profiles\


def claim_pending_jobs(limit=100, lease_seconds=300):
    now = timezone.now()
    expiry_time = now - timedelta(seconds=lease_seconds)

    claimed_jobs = []

    with transaction.atomic():
        pending_jobs = (
            PendingJobMatch.objects
            .select_for_update(skip_locked=True)
            .filter(
                Q(claimed_at__isnull=True)
                | Q(claimed_at__lt=expiry_time)
            )
            .order_by("id")[:limit]
        )

        for pending in pending_jobs:
            token = uuid.uuid4()

            pending.claimed_at = now
            pending.claim_token = token

            claimed_jobs.append({
                "id": pending.id,
                "job_id": pending.job_listing_id,
                "generation": pending.generation,
                "claim_token": token,
            })

        PendingJobMatch.objects.bulk_update(
            list(pending_jobs),
            ["claimed_at", "claim_token"],
        )

    return claimed_jobs
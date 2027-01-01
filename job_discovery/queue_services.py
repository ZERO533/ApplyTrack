
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import PendingProfileMatch, PendingJobMatch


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

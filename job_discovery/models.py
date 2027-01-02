from django.db import models

from .job_metadata.choices import (
    COMPENSATION_STATUS_CHOICES,
    EXPERIENCE_LEVEL_CHOICES,
    JOB_TYPE_CHOICES,
    SALARY_PERIOD_CHOICES,
    WORK_MODE_CHOICES,
)


class JobListing(models.Model):

    title = models.CharField(max_length=255)

    company_name = models.CharField(max_length=255)

    description = models.TextField(blank=True)

    location = models.CharField(max_length=255, blank=True)

    job_url = models.URLField(max_length=1000)

    source = models.CharField(max_length=100)

    external_id = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    salary_minimum = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    salary_maximum = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    salary_currency = models.CharField(
        max_length=10,
        null=True,
        blank=True,
    )

    salary_period = models.CharField(
        max_length=10,
        choices=SALARY_PERIOD_CHOICES,
        null=True,
        blank=True,
    )

    job_type = models.CharField(
        max_length=20,
        choices=JOB_TYPE_CHOICES,
        null=True,
        blank=True,
    )

    experience_level = models.CharField(
        max_length=10,
        choices=EXPERIENCE_LEVEL_CHOICES,
        null=True,
        blank=True,
    )

    work_mode = models.CharField(
        max_length=10,
        choices=WORK_MODE_CHOICES,
        null=True,
        blank=True,
    )

    compensation_status = models.CharField(
        max_length=10,
        choices=COMPENSATION_STATUS_CHOICES,
        default="UNKNOWN",
    )

    posted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True
    )

    discovered_at = models.DateTimeField(auto_now_add=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["source", "external_id"],
                condition=(
                    models.Q(external_id__isnull=False)
                    & ~models.Q(external_id="")
                ),
                name="unique_job_source_external_id",
            ),

            models.UniqueConstraint(
                fields=["source", "job_url"],
                condition=(
                    models.Q(external_id__isnull=True)
                    | models.Q(external_id="")
                ),
                name="unique_job_source_url_without_external_id",
            ),

            models.CheckConstraint(
                condition=(
                    models.Q(salary_minimum__isnull=True)
                    | models.Q(salary_maximum__isnull=True)
                    | models.Q(
                        salary_maximum__gte=models.F("salary_minimum")
                    )
                ),
                name="valid_job_listing_salary_range",
            ),
        ]

    def __str__(self):
        return f"{self.title} - {self.company_name}"


class ProfileJobMatch(models.Model):

    STATUS_CHOICES = [
        ("NEW", "New"),
        ("SAVED", "Saved"),
        ("DISMISSED", "Dismissed"),
    ]

    profile = models.ForeignKey(
        "profiles.JobSearchProfile",
        on_delete=models.CASCADE,
        related_name="job_matches",
    )

    job_listing = models.ForeignKey(
        "job_discovery.JobListing",
        on_delete=models.CASCADE,
        related_name="profile_matches",
    )

    match_score = models.PositiveSmallIntegerField()

    match_reasons = models.JSONField(default=list, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="NEW",
    )

    is_eligible = models.BooleanField(default=True)

    calculated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "job_listing"],
                name="unique_profile_job_match",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    match_score__gte=0,
                    match_score__lte=100,
                ),
                name="profile_job_match_score_0_100",
            ),
        ]

    def __str__(self):
        return f"{self.profile.profile_name} - {self.job_listing.title}"


class PendingProfileMatch(models.Model):

    profile = models.OneToOneField(
        "profiles.JobSearchProfile",
        on_delete=models.CASCADE,
        related_name="pending_match",
    )

    claimed_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
    )

    claim_token = models.UUIDField(
        null=True,
        blank=True,
    )

    generation = models.PositiveBigIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Pending profile match: {self.profile_id}"


class PendingJobMatch(models.Model):

    job_listing = models.OneToOneField(
        JobListing,
        on_delete=models.CASCADE,
        related_name="pending_match",
    )

    claimed_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
    )

    claim_token = models.UUIDField(
        null=True,
        blank=True,
    )

    generation = models.PositiveBigIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Pending job match: {self.job_listing_id}"
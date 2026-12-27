from django.db import models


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
        ]


    def __str__(self):
        return f"{self.title} - {self.company_name}"
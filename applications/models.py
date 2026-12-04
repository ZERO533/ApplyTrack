from django.db import models
from django.conf import settings
from django.utils import timezone


class JobApplication(models.Model):

    class Status(models.TextChoices):
        APPLIED = 'APPLIED', 'Applied'
        INTERVIEW = 'INTERVIEW', 'Interview'
        REJECTED = 'REJECTED', 'Rejected'
        SELECTED = 'SELECTED', 'Selected'
        OFFER_RECEIVED = 'OFFER_RECEIVED', 'Offer Received'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='job_applications'
    )

    company_name = models.CharField(max_length=200)
    company_domain = models.CharField(max_length=255,blank=True)
    job_title = models.CharField(max_length=200)
    job_description = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.APPLIED
    )

    application_date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    job_url = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    def __str__(self):
        return f"{self.job_title} at {self.company_name}"
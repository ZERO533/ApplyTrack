from django.contrib import admin
from .models import JobListing


@admin.register(JobListing)
class JobListingAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "company_name",
        "source",
        "is_active",
        "posted_at",
        "discovered_at",
    )

    list_filter = (
        "source",
        "is_active",
    )

    search_fields = (
        "title",
        "company_name",
        "external_id",
    )

    ordering = ("-discovered_at",)
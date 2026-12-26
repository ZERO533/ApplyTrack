
from django.test import TestCase
from django.db import IntegrityError, transaction

from .models import JobListing


class JobListingTests(TestCase):

    def test_duplicate_job_from_same_source_is_rejected(self):

        JobListing.objects.create(
            title="Python Developer Intern",
            company_name="ABC Technologies",
            job_url="https://example.com/job/123",
            source="API_A",
            external_id="123"
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                JobListing.objects.create(
                    title="Python Developer Intern",
                    company_name="ABC Technologies",
                    job_url="https://example.com/job/123",
                    source="API_A",
                    external_id="123"
                )

    def test_same_external_id_from_different_sources_is_allowed(self):

        JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A",
            external_id="123"
        )

        JobListing.objects.create(
            title="Python Developer",
            company_name="Company B",
            job_url="https://example.com/job/2",
            source="API_B",
            external_id="123"
        )

        self.assertEqual(JobListing.objects.count(), 2)

    def test_jobs_without_external_id_are_allowed(self):

        JobListing.objects.create(
            title="Django Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        JobListing.objects.create(
            title="Django Developer",
            company_name="Company B",
            job_url="https://example.com/job/2",
            source="API_A"
        )

        self.assertEqual(JobListing.objects.count(), 2)

    def test_jobs_with_empty_external_id_are_allowed(self):

        JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A",
            external_id=""
        )

        JobListing.objects.create(
            title="Python Developer",
            company_name="Company B",
            job_url="https://example.com/job/2",
            source="API_A",
            external_id=""
        )

        self.assertEqual(JobListing.objects.count(), 2)

    def test_job_is_active_by_default(self):

        job = JobListing.objects.create(
            title="Django Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        self.assertTrue(job.is_active)

    def test_discovered_at_is_set_automatically(self):

        job = JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        self.assertIsNotNone(job.discovered_at)

    def test_optional_fields_can_be_empty(self):

        job = JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        self.assertEqual(job.description, "")
        self.assertEqual(job.location, "")
        self.assertIsNone(job.posted_at)
        self.assertIsNone(job.expires_at)

    def test_job_string_representation(self):

        job = JobListing.objects.create(
            title="Django Developer",
            company_name="ABC Technologies",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        self.assertEqual(
            str(job),
            "Django Developer - ABC Technologies"
        )

    def test_expired_job_can_be_marked_inactive(self):

        job = JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        job.is_active = False
        job.save()

        job.refresh_from_db()

        self.assertFalse(job.is_active)
        self.assertEqual(JobListing.objects.count(), 1)

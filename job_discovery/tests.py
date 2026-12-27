
from django.test import TestCase
from django.db import IntegrityError, transaction
from .services import validate_job_data, JobImportError
from .services import (validate_job_data,normalize_job_data,JobImportError,)
from .services import (validate_job_data,normalize_job_data,prepare_job_data,JobImportError)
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

class JobImportValidationTests(TestCase):

    def test_valid_job_data_is_accepted(self):

        job_data = {
            "title": "Python Developer Intern",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        self.assertTrue(validate_job_data(job_data))

    def test_missing_title_is_rejected(self):

        job_data = {
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_empty_company_name_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": " ",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_invalid_url_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "not-a-valid-url",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_non_dictionary_data_is_rejected(self):

        with self.assertRaises(JobImportError):
            validate_job_data("Python Developer")

    def test_long_company_name_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "A" * 256,
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_long_job_title_is_rejected(self):

        job_data = {
            "title": "A" * 256,
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_numeric_location_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "location": 12345,
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_long_external_id_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": "A" * 256,
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_long_description_is_allowed(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "description": "A" * 5000,
        }

        self.assertTrue(validate_job_data(job_data))



class JobDataNormalizationTests(TestCase):

    def test_unnecessary_spaces_are_removed(self):

        job_data = {
            "title": " Python Developer ",
            "company_name": " ABC Technologies ",
            "job_url": " https://example.com/jobs/123 ",
            "source": " API_A ",
            "location": " Kolkata ",
            "external_id": " 123 ",
        }

        result = normalize_job_data(job_data)

        self.assertEqual(result["title"], "Python Developer")
        self.assertEqual(result["company_name"], "ABC Technologies")
        self.assertEqual(result["source"], "API_A")
        self.assertEqual(result["location"], "Kolkata")
        self.assertEqual(result["external_id"], "123")

    def test_original_dictionary_is_not_modified(self):

        job_data = {
            "title": " Python Developer ",
            "company_name": " ABC Technologies ",
            "job_url": " https://example.com/jobs/123 ",
            "source": " API_A ",
        }

        normalize_job_data(job_data)

        self.assertEqual(job_data["title"], " Python Developer ")
        self.assertEqual(job_data["source"], " API_A ")

    def test_optional_none_values_are_preserved(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": None,
        }

        result = normalize_job_data(job_data)

        self.assertIsNone(result["external_id"])


class JobDataPreparationTests(TestCase):

    def test_valid_data_is_normalized_and_returned(self):

        job_data = {
            "title": " Python Developer ",
            "company_name": " ABC Technologies ",
            "job_url": " https://example.com/jobs/123 ",
            "source": " API_A ",
            "location": " Kolkata ",
            "external_id": " 123 ",
        }

        result = prepare_job_data(job_data)

        self.assertEqual(result["title"], "Python Developer")
        self.assertEqual(result["company_name"], "ABC Technologies")
        self.assertEqual(result["source"], "API_A")
        self.assertEqual(result["location"], "Kolkata")
        self.assertEqual(result["external_id"], "123")

    def test_invalid_data_is_rejected_after_normalization(self):

        job_data = {
            "title": "   ",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            prepare_job_data(job_data)

    def test_original_data_remains_unchanged(self):

        job_data = {
            "title": " Python Developer ",
            "company_name": " ABC Technologies ",
            "job_url": " https://example.com/jobs/123 ",
            "source": " API_A ",
        }

        prepare_job_data(job_data)

        self.assertEqual(job_data["title"], " Python Developer ")
        self.assertEqual(job_data["source"], " API_A ")

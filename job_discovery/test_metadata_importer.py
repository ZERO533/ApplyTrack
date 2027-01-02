
from decimal import Decimal

from django.test import TestCase

from .models import JobListing
from .services import JobImportError, import_job


class JobMetadataImporterTests(TestCase):

    def get_basic_job_data(self):
        return {
            "title": "Python Developer Intern",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "TEST",
            "external_id": "123",
        }

    def get_complete_metadata(self):
        return {
            "salary_minimum": "15000",
            "salary_maximum": "30000",
            "salary_currency": "INR",
            "salary_period": "MONTHLY",
            "job_type": "INTERNSHIP",
            "experience_level": "FRESHER",
            "work_mode": "REMOTE",
            "compensation_status": "PAID",
        }

    def test_import_saves_complete_metadata(self):

        job_data = self.get_basic_job_data()
        job_data.update(self.get_complete_metadata())

        job = import_job(job_data)

        self.assertEqual(JobListing.objects.count(), 1)

        self.assertEqual(
            job.salary_minimum,
            Decimal("15000"),
        )
        self.assertEqual(
            job.salary_maximum,
            Decimal("30000"),
        )
        self.assertEqual(job.salary_currency, "INR")
        self.assertEqual(job.salary_period, "MONTHLY")
        self.assertEqual(job.job_type, "INTERNSHIP")
        self.assertEqual(job.experience_level, "FRESHER")
        self.assertEqual(job.work_mode, "REMOTE")
        self.assertEqual(job.compensation_status, "PAID")

    def test_import_without_metadata_uses_model_defaults(self):

        job = import_job(self.get_basic_job_data())

        self.assertEqual(JobListing.objects.count(), 1)

        self.assertIsNone(job.salary_minimum)
        self.assertIsNone(job.salary_maximum)
        self.assertIsNone(job.salary_currency)
        self.assertIsNone(job.salary_period)
        self.assertIsNone(job.job_type)
        self.assertIsNone(job.experience_level)
        self.assertIsNone(job.work_mode)
        self.assertEqual(job.compensation_status, "UNKNOWN")

    def test_reimport_updates_existing_metadata(self):

        job_data = self.get_basic_job_data()
        job_data.update(self.get_complete_metadata())

        first_job = import_job(job_data)

        updated_data = job_data.copy()
        updated_data["salary_minimum"] = "20000"
        updated_data["salary_maximum"] = "40000"
        updated_data["work_mode"] = "HYBRID"
        updated_data["compensation_status"] = "UNPAID"

        updated_job = import_job(updated_data)

        self.assertEqual(JobListing.objects.count(), 1)
        self.assertEqual(first_job.pk, updated_job.pk)

        self.assertEqual(
            updated_job.salary_minimum,
            Decimal("20000"),
        )
        self.assertEqual(
            updated_job.salary_maximum,
            Decimal("40000"),
        )
        self.assertEqual(updated_job.work_mode, "HYBRID")
        self.assertEqual(
            updated_job.compensation_status,
            "UNPAID",
        )

    def test_missing_metadata_does_not_overwrite_existing_values(self):

        job_data = self.get_basic_job_data()
        job_data.update(self.get_complete_metadata())

        job = import_job(job_data)

        updated_data = self.get_basic_job_data()
        updated_data["title"] = "Updated Python Developer"

        updated_job = import_job(updated_data)

        updated_job.refresh_from_db()

        self.assertEqual(JobListing.objects.count(), 1)
        self.assertEqual(updated_job.title, "Updated Python Developer")
        self.assertEqual(
            updated_job.salary_minimum,
            Decimal("15000"),
        )
        self.assertEqual(updated_job.salary_maximum, Decimal("30000"))
        self.assertEqual(updated_job.job_type, "INTERNSHIP")
        self.assertEqual(updated_job.work_mode, "REMOTE")
        self.assertEqual(updated_job.compensation_status, "PAID")

    def test_invalid_metadata_is_not_saved(self):

        job_data = self.get_basic_job_data()
        job_data["salary_minimum"] = "-5000"

        with self.assertRaises(JobImportError):
            import_job(job_data)

        self.assertEqual(JobListing.objects.count(), 0)

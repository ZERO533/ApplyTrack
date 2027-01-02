from decimal import Decimal

from django.test import SimpleTestCase

from .job_metadata.normalizers import normalize_job_metadata
from .job_metadata.validators import validate_job_metadata
from .services import (
    JobImportError,
    normalize_job_data,
    prepare_job_data,
    validate_job_data,
)


class JobMetadataNormalizationTests(SimpleTestCase):

    def test_salary_values_are_converted_to_decimal(self):
        result = normalize_job_metadata({
            "salary_minimum": "15000",
            "salary_maximum": "30000.50",
        })

        self.assertEqual(
            result["salary_minimum"],
            Decimal("15000"),
        )
        self.assertEqual(
            result["salary_maximum"],
            Decimal("30000.50"),
        )

    def test_enum_values_are_normalized(self):
        result = normalize_job_metadata({
            "job_type": "Full-time",
            "experience_level": "Entry-level",
            "work_mode": "On-site",
            "salary_period": "Monthly",
        })

        self.assertEqual(result["job_type"], "FULL_TIME")
        self.assertEqual(result["experience_level"], "ENTRY")
        self.assertEqual(result["work_mode"], "ONSITE")
        self.assertEqual(result["salary_period"], "MONTHLY")

    def test_currency_is_uppercase(self):
        result = normalize_job_metadata({
            "salary_currency": " inr ",
        })

        self.assertEqual(result["salary_currency"], "INR")

    def test_missing_compensation_status_becomes_unknown(self):
        result = normalize_job_metadata({})

        self.assertEqual(
            result["compensation_status"],
            "UNKNOWN",
        )

    def test_invalid_salary_number_is_rejected(self):
        with self.assertRaises(ValueError):
            normalize_job_metadata({
                "salary_minimum": "not-a-number",
            })


class JobMetadataValidationTests(SimpleTestCase):

    def test_valid_metadata_is_accepted(self):
        data = {
            "salary_minimum": Decimal("15000"),
            "salary_maximum": Decimal("30000"),
            "salary_currency": "INR",
            "salary_period": "MONTHLY",
            "job_type": "INTERNSHIP",
            "experience_level": "FRESHER",
            "work_mode": "REMOTE",
            "compensation_status": "PAID",
        }

        self.assertTrue(validate_job_metadata(data))

    def test_negative_salary_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_job_metadata({
                "salary_minimum": Decimal("-1000"),
            })

    def test_maximum_salary_below_minimum_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_job_metadata({
                "salary_minimum": Decimal("30000"),
                "salary_maximum": Decimal("20000"),
            })

    def test_invalid_job_type_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_job_metadata({
                "job_type": "TEMPORARY",
            })

    def test_invalid_experience_level_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_job_metadata({
                "experience_level": "EXPERT",
            })

    def test_invalid_work_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_job_metadata({
                "work_mode": "FLEXIBLE",
            })

    def test_invalid_compensation_status_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_job_metadata({
                "compensation_status": "UNKNOWN_PAID",
            })

    def test_salary_with_more_than_two_decimal_places_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_job_metadata({
                "salary_minimum": Decimal("15000.123"),
            })

    def test_missing_metadata_is_allowed(self):
        self.assertTrue(validate_job_metadata({}))


class JobMetadataServiceIntegrationTests(SimpleTestCase):

    def get_basic_job_data(self):
        return {
            "title": "Python Developer Intern",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "TEST",
        }

    def test_existing_job_data_without_metadata_remains_valid(self):
        data = self.get_basic_job_data()

        self.assertTrue(validate_job_data(data))

    def test_metadata_is_normalized_during_preparation(self):
        data = self.get_basic_job_data()
        data.update({
            "salary_minimum": "15000",
            "salary_maximum": "25000",
            "salary_currency": "inr",
            "salary_period": "monthly",
            "job_type": "internship",
            "experience_level": "fresher",
            "work_mode": "remote",
            "compensation_status": "paid",
        })

        prepared = prepare_job_data(data)

        self.assertEqual(
            prepared["salary_minimum"],
            Decimal("15000"),
        )
        self.assertEqual(prepared["salary_currency"], "INR")
        self.assertEqual(prepared["salary_period"], "MONTHLY")
        self.assertEqual(prepared["job_type"], "INTERNSHIP")
        self.assertEqual(prepared["experience_level"], "FRESHER")
        self.assertEqual(prepared["work_mode"], "REMOTE")
        self.assertEqual(prepared["compensation_status"], "PAID")

    def test_invalid_metadata_raises_job_import_error(self):
        data = self.get_basic_job_data()
        data["job_type"] = "INVALID_TYPE"

        with self.assertRaises(JobImportError):
            prepare_job_data(data)

    def test_invalid_salary_range_raises_job_import_error(self):
        data = self.get_basic_job_data()
        data["salary_minimum"] = "30000"
        data["salary_maximum"] = "20000"

        with self.assertRaises(JobImportError):
            prepare_job_data(data)
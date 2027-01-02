
from django.contrib.auth import get_user_model
from django.test import TestCase

from profiles.models import (
    JobSearchProfile,
    ProfileExperienceLevel,
    ProfileJobType,
    ProfileWorkMode,
)
from job_discovery.models import JobListing
from job_discovery.matching_metadata import (
    match_salary,
    match_job_type,
    match_experience_level,
    match_work_mode,
    match_compensation,
    match_job_metadata,
)


User = get_user_model()


class JobMetadataMatchingTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="metadata_tester",
            password="test-password",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Backend Developer",
            salary_minimum=20000,
            salary_maximum=50000,
            salary_currency="INR",
            salary_period="MONTHLY",
            allow_unpaid=False,
        )

        self.job = JobListing.objects.create(
            title="Python Developer Intern",
            company_name="Example Technologies",
            job_url="https://example.com/jobs/1",
            source="TEST",
            salary_minimum=25000,
            salary_maximum=40000,
            salary_currency="INR",
            salary_period="MONTHLY",
            job_type="INTERNSHIP",
            experience_level="FRESHER",
            work_mode="REMOTE",
            compensation_status="PAID",
        )

    def test_salary_ranges_overlap(self):
        self.assertIsNone(
            match_salary(self.profile, self.job)
        )

    def test_salary_below_preferred_minimum(self):
        self.job.salary_minimum = 10000
        self.job.salary_maximum = 15000

        result = match_salary(self.profile, self.job)

        self.assertIsNotNone(result)
        self.assertIn("below", result.lower())

    def test_salary_above_preferred_maximum(self):
        self.job.salary_minimum = 60000
        self.job.salary_maximum = 80000

        result = match_salary(self.profile, self.job)

        self.assertIsNotNone(result)
        self.assertIn("above", result.lower())

    def test_salary_currency_mismatch_is_not_compared(self):
        self.job.salary_currency = "USD"

        self.assertIsNone(
            match_salary(self.profile, self.job)
        )

    def test_missing_salary_metadata_is_not_a_mismatch(self):
        self.job.salary_minimum = None
        self.job.salary_maximum = None

        self.assertIsNone(
            match_salary(self.profile, self.job)
        )

    def test_matching_job_type(self):
        ProfileJobType.objects.create(
            profile=self.profile,
            job_type="INTERNSHIP",
        )

        self.assertIsNone(
            match_job_type(self.profile, self.job)
        )

    def test_different_job_type_is_a_mismatch(self):
        ProfileJobType.objects.create(
            profile=self.profile,
            job_type="FULL_TIME",
        )

        result = match_job_type(self.profile, self.job)

        self.assertIsNotNone(result)
        self.assertIn("job type", result.lower())

    def test_matching_experience_level(self):
        ProfileExperienceLevel.objects.create(
            profile=self.profile,
            experience_level="FRESHER",
        )

        self.assertIsNone(
            match_experience_level(self.profile, self.job)
        )

    def test_different_experience_level_is_a_mismatch(self):
        ProfileExperienceLevel.objects.create(
            profile=self.profile,
            experience_level="SENIOR",
        )

        result = match_experience_level(
            self.profile,
            self.job,
        )

        self.assertIsNotNone(result)
        self.assertIn("experience", result.lower())

    def test_matching_work_mode(self):
        ProfileWorkMode.objects.create(
            profile=self.profile,
            work_mode="REMOTE",
        )

        self.assertIsNone(
            match_work_mode(self.profile, self.job)
        )

    def test_different_work_mode_is_a_mismatch(self):
        ProfileWorkMode.objects.create(
            profile=self.profile,
            work_mode="ONSITE",
        )

        result = match_work_mode(self.profile, self.job)

        self.assertIsNotNone(result)
        self.assertIn("work mode", result.lower())

    def test_unpaid_job_is_a_mismatch_when_not_allowed(self):
        self.job.compensation_status = "UNPAID"

        result = match_compensation(
            self.profile,
            self.job,
        )

        self.assertIsNotNone(result)
        self.assertIn("unpaid", result.lower())

    def test_unpaid_job_is_allowed_by_profile(self):
        self.profile.allow_unpaid = True
        self.job.compensation_status = "UNPAID"

        self.assertIsNone(
            match_compensation(self.profile, self.job)
        )

    def test_unknown_compensation_is_not_a_mismatch(self):
        self.job.compensation_status = "UNKNOWN"

        self.assertIsNone(
            match_compensation(self.profile, self.job)
        )

    def test_missing_job_preferences_do_not_create_mismatches(self):
        self.job.salary_minimum = None
        self.job.salary_maximum = None
        self.job.salary_currency = None
        self.job.salary_period = None
        self.job.job_type = None
        self.job.experience_level = None
        self.job.work_mode = None
        self.job.compensation_status = "UNKNOWN"

        result = match_job_metadata(
            self.profile,
            self.job,
        )

        self.assertEqual(result["mismatches"], [])
        self.assertEqual(result["reasons"], [])

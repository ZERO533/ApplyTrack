
from django.contrib.auth import get_user_model
from django.test import TestCase

from profiles.models import (
    JobSearchProfile,
    ProfileJobType,
    ProfileExperienceLevel,
    ProfileWorkMode,
)
from job_discovery.models import JobListing
from job_discovery.matching_penalties import (
    calculate_metadata_penalty,
    MAX_METADATA_PENALTY,
)


User = get_user_model()


class MetadataPenaltyTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="penalty_tester",
            password="test-password",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Backend Developer",
            salary_minimum=30000,
            salary_maximum=50000,
            salary_currency="INR",
            salary_period="MONTHLY",
            salary_filter_mode="STRICT",
            allow_unpaid=False,
        )

        self.job = JobListing.objects.create(
            title="Python Developer",
            company_name="Example Technologies",
            job_url="https://example.com/jobs/penalty-test",
            source="TEST",
            salary_minimum=10000,
            salary_maximum=20000,
            salary_currency="INR",
            salary_period="MONTHLY",
            job_type="INTERNSHIP",
            experience_level="FRESHER",
            work_mode="REMOTE",
            compensation_status="PAID",
        )

    def test_no_mismatch_has_zero_penalty(self):
        self.profile.salary_minimum = None
        self.profile.salary_maximum = None
        self.profile.save()

        result = calculate_metadata_penalty(
            self.profile,
            self.job,
        )

        self.assertEqual(result["penalty"], 0)
        self.assertEqual(result["reasons"], [])

    def test_strict_salary_mismatch_costs_ten_points(self):
        result = calculate_metadata_penalty(
            self.profile,
            self.job,
        )

        self.assertEqual(result["penalty"], 10)

    def test_flexible_salary_mismatch_costs_five_points(self):
        self.profile.salary_filter_mode = "FLEXIBLE"
        self.profile.save()

        result = calculate_metadata_penalty(
            self.profile,
            self.job,
        )

        self.assertEqual(result["penalty"], 5)

    def test_job_type_mismatch_costs_eight_points(self):
        ProfileJobType.objects.create(
            profile=self.profile,
            job_type="FULL_TIME",
        )

        self.profile.salary_minimum = None
        self.profile.salary_maximum = None
        self.profile.save()

        result = calculate_metadata_penalty(
            self.profile,
            self.job,
        )

        self.assertEqual(result["penalty"], 8)

    def test_experience_mismatch_costs_eight_points(self):
        ProfileExperienceLevel.objects.create(
            profile=self.profile,
            experience_level="SENIOR",
        )

        self.profile.salary_minimum = None
        self.profile.salary_maximum = None
        self.profile.save()

        result = calculate_metadata_penalty(
            self.profile,
            self.job,
        )

        self.assertEqual(result["penalty"], 8)

    def test_work_mode_mismatch_costs_eight_points(self):
        ProfileWorkMode.objects.create(
            profile=self.profile,
            work_mode="ONSITE",
        )

        self.profile.salary_minimum = None
        self.profile.salary_maximum = None
        self.profile.save()

        result = calculate_metadata_penalty(
            self.profile,
            self.job,
        )

        self.assertEqual(result["penalty"], 8)

    def test_unpaid_job_mismatch_costs_fifteen_points(self):
        self.job.compensation_status = "UNPAID"
        self.job.save()

        self.profile.salary_minimum = None
        self.profile.salary_maximum = None
        self.profile.save()

        result = calculate_metadata_penalty(
            self.profile,
            self.job,
        )

        self.assertEqual(result["penalty"], 15)

    def test_combined_penalty_is_capped_at_thirty_five(self):
        ProfileJobType.objects.create(
            profile=self.profile,
            job_type="FULL_TIME",
        )

        ProfileExperienceLevel.objects.create(
            profile=self.profile,
            experience_level="SENIOR",
        )

        ProfileWorkMode.objects.create(
            profile=self.profile,
            work_mode="ONSITE",
        )

        self.job.compensation_status = "UNPAID"
        self.job.save()

        result = calculate_metadata_penalty(
            self.profile,
            self.job,
        )

        self.assertEqual(
            result["penalty"],
            MAX_METADATA_PENALTY,
        )

    def test_missing_metadata_does_not_add_penalty(self):
        self.job.salary_minimum = None
        self.job.salary_maximum = None
        self.job.salary_currency = None
        self.job.salary_period = None
        self.job.job_type = None
        self.job.experience_level = None
        self.job.work_mode = None
        self.job.compensation_status = "UNKNOWN"
        self.job.save()

        result = calculate_metadata_penalty(
            self.profile,
            self.job,
        )

        self.assertEqual(result["penalty"], 0)
        self.assertEqual(result["reasons"], [])

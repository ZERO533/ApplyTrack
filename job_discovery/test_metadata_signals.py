
from django.test import TestCase
from django.contrib.auth import get_user_model

from profiles.models import (
    JobSearchProfile,
    ProfileJobType,
    ProfileExperienceLevel,
    ProfileWorkMode,
)

from .models import (
    JobListing,
    PendingJobMatch,
    PendingProfileMatch,
)


class JobMetadataSignalTests(TestCase):

    def create_job(self):
        return JobListing.objects.create(
            title="Python Developer",
            company_name="Example Company",
            description="Python and Django development",
            location="Remote",
            job_url="https://example.com/jobs/1",
            source="TEST",
        )

    def get_generation(self, job):
        return PendingJobMatch.objects.get(
            job_listing=job
        ).generation

    def test_updating_each_metadata_field_increments_generation(self):
        job = self.create_job()

        updates = {
            "salary_minimum": 30000,
            "salary_maximum": 50000,
            "salary_currency": "INR",
            "salary_period": "MONTHLY",
            "job_type": "INTERNSHIP",
            "experience_level": "FRESHER",
            "work_mode": "REMOTE",
            "compensation_status": "PAID",
        }

        for field, value in updates.items():
            with self.subTest(field=field):
                initial_generation = self.get_generation(job)

                setattr(job, field, value)
                job.save(update_fields=[field])

                self.assertEqual(
                    self.get_generation(job),
                    initial_generation + 1,
                )

    def test_unsaved_metadata_change_is_ignored_with_update_fields(self):
        job = self.create_job()

        job.job_type = "INTERNSHIP"
        job.company_name = "Updated Company"

        job.save(update_fields=["company_name"])

        self.assertEqual(
            self.get_generation(job),
            1,
        )


class ProfileMetadataSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "metadata_profile_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer Profile",
            required_keyword_match=True,
            is_active=True,
        )

    def get_generation(self):
        return PendingProfileMatch.objects.get(
            profile=self.profile
        ).generation

    def test_updating_each_metadata_field_increments_generation(self):
        updates = {
            "salary_minimum": 30000,
            "salary_maximum": 50000,
            "salary_currency": "USD",
            "salary_period": "YEARLY",
            "salary_filter_mode": "STRICT",
            "allow_unpaid": True,
        }

        for field, value in updates.items():
            with self.subTest(field=field):
                initial_generation = self.get_generation()

                setattr(self.profile, field, value)
                self.profile.save(update_fields=[field])

                self.assertEqual(
                    self.get_generation(),
                    initial_generation + 1,
                )

    def test_unsaved_metadata_change_is_ignored_with_update_fields(self):
        self.profile.allow_unpaid = True
        self.profile.profile_name = "Updated Profile"

        self.profile.save(update_fields=["profile_name"])

        self.assertEqual(
            self.get_generation(),
            1,
        )


class ProfilePreferenceSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "metadata_preference_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer Profile",
            required_keyword_match=True,
            is_active=True,
        )

    def get_generation(self):
        return PendingProfileMatch.objects.get(
            profile=self.profile
        ).generation

    def test_creating_updating_and_deleting_each_preference_queues_profile(self):
        preferences = (
            (
                ProfileJobType,
                "job_type",
                "INTERNSHIP",
                "FULL_TIME",
            ),
            (
                ProfileExperienceLevel,
                "experience_level",
                "FRESHER",
                "JUNIOR",
            ),
            (
                ProfileWorkMode,
                "work_mode",
                "REMOTE",
                "HYBRID",
            ),
        )

        for model, field, initial_value, updated_value in preferences:
            with self.subTest(model=model.__name__):
                initial_generation = self.get_generation()

                preference = model.objects.create(
                    profile=self.profile,
                    **{field: initial_value},
                )

                self.assertEqual(
                    self.get_generation(),
                    initial_generation + 1,
                )

                setattr(preference, field, updated_value)
                preference.save()

                self.assertEqual(
                    self.get_generation(),
                    initial_generation + 2,
                )

                preference.delete()

                self.assertEqual(
                    self.get_generation(),
                    initial_generation + 3,
                )

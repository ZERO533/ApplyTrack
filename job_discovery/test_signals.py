from django.test import TestCase
from django.contrib.auth import get_user_model

from profiles.models import (
    JobSearchProfile,
    ProfileKeyword,
    ProfileLocation,
    ProfileJobTitle,
    ProfileCareerField,
    Skill,

)
from .models import (
    JobListing,
    PendingJobMatch,
    PendingProfileMatch,
)

class JobListingSignalTests(TestCase):

    def create_job(self):
        return JobListing.objects.create(
            title="Python Developer",
            company_name="Example Company",
            description="Python and Django development",
            location="Remote",
            job_url="https://example.com/jobs/1",
            source="TEST",
        )

    def test_creating_job_adds_it_to_pending_queue(self):
        job = self.create_job()

        pending = PendingJobMatch.objects.get(
            job_listing=job
        )

        self.assertEqual(pending.generation, 1)

    def test_updating_matching_field_increments_generation(self):
        job = self.create_job()

        job.title = "Django Developer"
        job.save()

        pending = PendingJobMatch.objects.get(
            job_listing=job
        )

        self.assertEqual(pending.generation, 2)

    def test_updating_non_matching_field_does_not_increment_generation(self):
        job = self.create_job()

        job.company_name = "New Company Name"
        job.save()

        pending = PendingJobMatch.objects.get(
            job_listing=job
        )

        self.assertEqual(pending.generation, 1)

    def test_unsaved_matching_field_change_is_ignored_with_update_fields(self):
        job = self.create_job()

        job.title = "Unsaved Title Change"
        job.company_name = "Updated Company"
        job.save(update_fields=["company_name"])

        pending = PendingJobMatch.objects.get(
            job_listing=job
        )

        self.assertEqual(pending.generation, 1)

class JobSearchProfileSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "signals_test_user"},
            password="testpass123",
        )

    def create_profile(self):
        return JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer Profile",
            required_keyword_match=True,
            is_active=True,
        )

    def test_creating_profile_adds_it_to_pending_queue(self):
        profile = self.create_profile()

        pending = PendingProfileMatch.objects.get(
            profile=profile
        )

        self.assertEqual(pending.generation, 1)

    def test_updating_is_active_increments_generation(self):
        profile = self.create_profile()

        profile.is_active = False
        profile.save()

        pending = PendingProfileMatch.objects.get(
            profile=profile
        )

        self.assertEqual(pending.generation, 2)

    def test_updating_required_keyword_match_increments_generation(self):
        profile = self.create_profile()

        profile.required_keyword_match = False
        profile.save()

        pending = PendingProfileMatch.objects.get(
            profile=profile
        )

        self.assertEqual(pending.generation, 2)

    def test_updating_unrelated_field_does_not_increment_generation(self):
        profile = self.create_profile()

        profile.profile_name = "Django Developer Profile"
        profile.save()

        pending = PendingProfileMatch.objects.get(
            profile=profile
        )

        self.assertEqual(pending.generation, 1)

    def test_unsaved_matching_field_change_is_ignored_with_update_fields(self):
        profile = self.create_profile()

        profile.is_active = False
        profile.profile_name = "Updated Profile"
        profile.save(update_fields=["profile_name"])

        pending = PendingProfileMatch.objects.get(
            profile=profile
        )

        self.assertEqual(pending.generation, 1)


class ProfileKeywordSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "keyword_test_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer Profile",
            required_keyword_match=True,
            is_active=True,
        )

    def create_keyword(self):
        return ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Python",
            keyword_type="REQUIRED",
        )

    def test_creating_keyword_queues_profile(self):
        keyword = self.create_keyword()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )

        self.assertEqual(pending.generation, 2)

    def test_updating_keyword_increments_generation(self):
        keyword = self.create_keyword()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        keyword.keyword = "Django"
        keyword.save()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )

    def test_deleting_keyword_increments_generation(self):
        keyword = self.create_keyword()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        keyword.delete()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )


class ProfileLocationSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "location_test_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer Profile",
            required_keyword_match=True,
            is_active=True,
        )

    def create_location(self):
        return ProfileLocation.objects.create(
            profile=self.profile,
            city="Kolkata",
            country="India",
            is_remote=False,
            is_international=False,
        )

    def test_creating_location_queues_profile(self):
        self.create_location()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )

        self.assertEqual(pending.generation, 2)

    def test_updating_location_increments_generation(self):
        location = self.create_location()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        location.city = "Bangalore"
        location.save()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )

    def test_deleting_location_increments_generation(self):
        location = self.create_location()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        location.delete()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )



class ProfileJobTitleSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "jobtitle_test_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer Profile",
            required_keyword_match=True,
            is_active=True,
        )

    def create_job_title(self):
        return ProfileJobTitle.objects.create(
            profile=self.profile,
            title="Python Developer",
        )

    def test_creating_job_title_queues_profile(self):
        self.create_job_title()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )

        self.assertEqual(pending.generation, 2)

    def test_updating_job_title_increments_generation(self):
        job_title = self.create_job_title()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        job_title.title = "Django Developer"
        job_title.save()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )

    def test_deleting_job_title_increments_generation(self):
        job_title = self.create_job_title()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        job_title.delete()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )


# ProfileCareerField tests

class ProfileCareerFieldSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "career_field_test_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Career Field Profile",
            required_keyword_match=True,
            is_active=True,
        )

    def create_career_field(self):
        return ProfileCareerField.objects.create(
            profile=self.profile,
            field_name="Software Development",
        )

    def test_creating_career_field_queues_profile(self):
        self.create_career_field()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )

        self.assertEqual(pending.generation, 2)

    def test_updating_career_field_increments_generation(self):
        career_field = self.create_career_field()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        career_field.field_name = "Backend Development"
        career_field.save()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )

    def test_deleting_career_field_increments_generation(self):
        career_field = self.create_career_field()

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        career_field.delete()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )


# Profile skills M2M tests

class ProfileSkillsSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "skills_test_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Skills Profile",
            required_keyword_match=True,
            is_active=True,
        )

        self.skill = Skill.objects.create(
            user=self.user,
            name="Python",
        )

    def test_adding_skill_queues_profile(self):
        self.profile.skills.add(self.skill)

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )

        self.assertEqual(pending.generation, 2)

    def test_removing_skill_increments_generation(self):
        self.profile.skills.add(self.skill)

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        self.profile.skills.remove(self.skill)

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )

    def test_clearing_skills_increments_generation(self):
        self.profile.skills.add(self.skill)

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        self.profile.skills.clear()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )


# Skill rename and deletion tests

class SkillSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "skill_signal_test_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Skill Signal Profile",
            required_keyword_match=True,
            is_active=True,
        )

        self.skill = Skill.objects.create(
            user=self.user,
            name="Python",
        )

        self.profile.skills.add(self.skill)

    def test_renaming_skill_increments_generation(self):
        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        self.skill.name = "Django"
        self.skill.save()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )

    def test_deleting_skill_increments_generation(self):
        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        self.skill.delete()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )

class SkillDeleteSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "skill_delete_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Profile",
            required_keyword_match=True,
            is_active=True,
        )

        self.skill = Skill.objects.create(
            user=self.user,
            name="Python",
        )

        self.profile.skills.add(self.skill)

    def test_deleting_skill_queues_profile(self):
        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )

        initial_generation = pending.generation

        self.skill.delete()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )

class ProfileSkillsSignalTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "profile_skills_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Profile",
            required_keyword_match=True,
            is_active=True,
        )

        self.skill = Skill.objects.create(
            user=self.user,
            name="Python",
        )

    def test_adding_skill_queues_profile(self):
        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )



        self.profile.skills.add(self.skill)

        pending.refresh_from_db()


        self.assertEqual(pending.generation, 2)

    def test_removing_skill_queues_profile(self):
        self.profile.skills.add(self.skill)

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        self.profile.skills.remove(self.skill)

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )

    def test_clearing_skills_queues_profile(self):
        self.profile.skills.add(self.skill)

        pending = PendingProfileMatch.objects.get(
            profile=self.profile
        )
        initial_generation = pending.generation

        self.profile.skills.clear()

        pending.refresh_from_db()

        self.assertEqual(
            pending.generation,
            initial_generation + 1,
        )


    def get_generation(self):
        return PendingProfileMatch.objects.get(
            profile=self.profile
        ).generation

    def test_reverse_adding_skill_queues_profile(self):
        initial_generation = self.get_generation()

        self.skill.profiles.add(self.profile)

        self.assertEqual(
            self.get_generation(),
            initial_generation + 1,
        )


    def test_reverse_removing_skill_queues_profile(self):
        self.profile.skills.add(self.skill)

        initial_generation = self.get_generation()

        self.skill.profiles.remove(self.profile)

        self.assertEqual(
            self.get_generation(),
            initial_generation + 1,
        )


    def test_reverse_clearing_skill_queues_profile(self):
        self.profile.skills.add(self.skill)

        initial_generation = self.get_generation()

        self.skill.profiles.clear()

        self.assertEqual(
            self.get_generation(),
            initial_generation + 1,
        )

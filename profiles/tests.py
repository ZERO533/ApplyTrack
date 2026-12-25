from django.test import TestCase
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import UserResume, JobSearchProfile ,Skill, ProfileKeyword, ProfileLocation, ProfileJobTitle, ProfileJobType, ProfileExperienceLevel, ProfileWorkMode, ProfileCareerField, UserEducation

from .models import UserResume

User = get_user_model()


class UserResumeTests(TestCase):

    def test_user_cannot_have_two_default_resumes(self):
        user = User.objects.create_user(
            username='testuser',
            password='testpassword123'
        )

        UserResume.objects.create(
            user=user,
            resume_name='Resume 1',
            is_default=True
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserResume.objects.create(
                    user=user,
                    resume_name='Resume 2',
                    is_default=True
                )
    def test_user_cannot_have_duplicate_resume_names(self):
        user = User.objects.create_user(
            username='testuser2',
            password='testpassword123'
        )

        UserResume.objects.create(
            user=user,
            resume_name='Python Developer Resume'
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserResume.objects.create(
                    user=user,
                    resume_name='Python Developer Resume'
                )
    
    def test_different_users_can_have_same_resume_name(self):
        user1 = User.objects.create_user(
            username='user_one',
            password='testpassword123'
        )

        user2 = User.objects.create_user(
            username='user_two',
            password='testpassword123'
        )

        resume1 = UserResume.objects.create(
            user=user1,
            resume_name='Python Developer Resume'
        )

        resume2 = UserResume.objects.create(
            user=user2,
            resume_name='Python Developer Resume'
        )

        self.assertEqual(UserResume.objects.count(), 2)

        self.assertEqual(
            resume1.resume_name,
            resume2.resume_name
        )
        
    def test_resume_file_cannot_exceed_5_mb(self):
        user = User.objects.create_user(
            username='file_test_user',
            password='testpassword123'
        )

        large_file = SimpleUploadedFile(
            'resume.pdf',
            b'a' * (5 * 1024 * 1024 + 1),
            content_type='application/pdf'
        )

        resume = UserResume(
            user=user,
            resume_name='Large Resume',
            resume_file=large_file
        )

        with self.assertRaises(ValidationError):
            resume.full_clean()
    
    def test_resume_rejects_invalid_file_extension(self):
        user = User.objects.create_user(
            username='extension_test_user',
            password='testpassword123'
        )

        invalid_file = SimpleUploadedFile(
            'resume.exe',
            b'test content',
            content_type='application/octet-stream'
        )

        resume = UserResume(
            user=user,
            resume_name='Invalid Resume',
            resume_file=invalid_file
        )

        with self.assertRaises(ValidationError):
            resume.full_clean()
    
    def test_resume_name_cannot_contain_only_spaces(self):
        user = User.objects.create_user(
            username='space_test_user',
            password='testpassword123'
        )

        resume = UserResume(
            user=user,
            resume_name='     '
        )

        with self.assertRaises(ValidationError):
            resume.full_clean()



class JobSearchProfileTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='profile_user',
            password='testpassword123'
        )

    def test_maximum_salary_cannot_be_less_than_minimum(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                JobSearchProfile.objects.create(
                    user=self.user,
                    profile_name='Invalid Salary Profile',
                    salary_minimum=50000,
                    salary_maximum=30000
                )

    def test_valid_salary_range_is_allowed(self):
        profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name='Valid Salary Profile',
            salary_minimum=30000,
            salary_maximum=50000
        )

        self.assertEqual(profile.salary_minimum, 30000)
        self.assertEqual(profile.salary_maximum, 50000)

    def test_user_cannot_have_duplicate_profile_names(self):
        JobSearchProfile.objects.create(
            user=self.user,
            profile_name='Python Developer'
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                JobSearchProfile.objects.create(
                    user=self.user,
                    profile_name='Python Developer'
                )

    def test_different_users_can_have_same_profile_name(self):
        another_user = User.objects.create_user(
            username='another_profile_user',
            password='testpassword123'
        )

        profile1 = JobSearchProfile.objects.create(
            user=self.user,
            profile_name='Python Developer'
        )

        profile2 = JobSearchProfile.objects.create(
            user=another_user,
            profile_name='Python Developer'
        )

        self.assertEqual(
            JobSearchProfile.objects.count(),
            2
        )

    def test_user_cannot_select_another_users_resume(self):
        another_user = User.objects.create_user(
            username='resume_owner',
            password='testpassword123'
        )

        resume = UserResume.objects.create(
            user=another_user,
            resume_name='Private Resume'
        )

        profile = JobSearchProfile(
            user=self.user,
            profile_name='My Profile',
            preferred_resume=resume
        )

        with self.assertRaises(ValidationError):
            profile.full_clean()

    def test_user_cannot_select_another_users_skill(self):
        another_user = User.objects.create_user(
            username='skill_owner',
            password='testpassword123'
        )

        skill = Skill.objects.create(
            user=another_user,
            name='Python'
        )

        profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name='My Skill Profile'
        )

        profile.skills.add(skill)

        with self.assertRaises(ValidationError):
            profile.full_clean()




class ProfilePreferenceTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='preference_user',
            password='testpassword123'
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name='Software Developer'
        )

    def assert_duplicate_rejected(self, create_first, create_second):
        create_first()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                create_second()

    def test_duplicate_job_title_rejected(self):
        self.assert_duplicate_rejected(
            lambda: ProfileJobTitle.objects.create(
                profile=self.profile,
                title='Python Developer'
            ),
            lambda: ProfileJobTitle.objects.create(
                profile=self.profile,
                title='Python Developer'
            )
        )

    def test_duplicate_job_type_rejected(self):
        self.assert_duplicate_rejected(
            lambda: ProfileJobType.objects.create(
                profile=self.profile,
                job_type='INTERNSHIP'
            ),
            lambda: ProfileJobType.objects.create(
                profile=self.profile,
                job_type='INTERNSHIP'
            )
        )

    def test_duplicate_experience_level_rejected(self):
        self.assert_duplicate_rejected(
            lambda: ProfileExperienceLevel.objects.create(
                profile=self.profile,
                experience_level='FRESHER'
            ),
            lambda: ProfileExperienceLevel.objects.create(
                profile=self.profile,
                experience_level='FRESHER'
            )
        )

    def test_duplicate_work_mode_rejected(self):
        self.assert_duplicate_rejected(
            lambda: ProfileWorkMode.objects.create(
                profile=self.profile,
                work_mode='REMOTE'
            ),
            lambda: ProfileWorkMode.objects.create(
                profile=self.profile,
                work_mode='REMOTE'
            )
        )

    def test_duplicate_career_field_rejected(self):
        self.assert_duplicate_rejected(
            lambda: ProfileCareerField.objects.create(
                profile=self.profile,
                field_name='Software Development'
            ),
            lambda: ProfileCareerField.objects.create(
                profile=self.profile,
                field_name='Software Development'
            )
        )

    def test_duplicate_keyword_rejected(self):
        self.assert_duplicate_rejected(
            lambda: ProfileKeyword.objects.create(
                profile=self.profile,
                keyword='Django',
                keyword_type='REQUIRED'
            ),
            lambda: ProfileKeyword.objects.create(
                profile=self.profile,
                keyword='Django',
                keyword_type='REQUIRED'
            )
        )

    def test_duplicate_location_rejected(self):
        self.assert_duplicate_rejected(
            lambda: ProfileLocation.objects.create(
                profile=self.profile,
                city='Kolkata',
                country='India',
                is_remote=False,
                is_international=False
            ),
            lambda: ProfileLocation.objects.create(
                profile=self.profile,
                city='Kolkata',
                country='India',
                is_remote=False,
                is_international=False
            )
        )

    def test_education_year_before_1950_rejected(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserEducation.objects.create(
                    user=self.user,
                    education_level='BACHELOR',
                    degree='B.Tech',
                    branch='Information Technology',
                    institution='Test University',
                    graduation_year=1949,
                    status='PURSUING'
                )

    def test_valid_education_year_allowed(self):
        education = UserEducation.objects.create(
            user=self.user,
            education_level='BACHELOR',
            degree='B.Tech',
            branch='Information Technology',
            institution='Test University',
            graduation_year=2028,
            status='PURSUING'
        )

        self.assertEqual(education.graduation_year, 2028)

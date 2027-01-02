
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from zipfile import ZipFile

from .models import (
    JobSearchProfile,
    Skill,
    ProfileKeyword,
    ProfileLocation,
    ProfileJobTitle,
    ProfileJobType,
    ProfileExperienceLevel,
    ProfileWorkMode,
    ProfileCareerField,
    UserEducation,
    UserResume,
)


User = get_user_model()


class Stage7ManagementViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='stage7_user',
            password='testpassword123',
        )

        self.other_user = User.objects.create_user(
            username='stage7_other',
            password='testpassword123',
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name='Backend Developer',
        )

        self.other_profile = JobSearchProfile.objects.create(
            user=self.other_user,
            profile_name='Other Profile',
        )

        self.client.login(
            username='stage7_user',
            password='testpassword123',
        )

    def test_location_creation(self):
        response = self.client.post(
            reverse('location_create', args=[self.profile.pk]),
            {
                'city': 'Kolkata',
                'country': 'India',
                'is_remote': False,
                'is_international': False,
            },
        )

        self.assertRedirects(
            response,
            reverse('profile_edit', args=[self.profile.pk]),
        )

        self.assertTrue(
            ProfileLocation.objects.filter(
                profile=self.profile,
                city='Kolkata',
                country='India',
            ).exists()
        )

    def test_job_title_creation(self):
        response = self.client.post(
            reverse('job_title_create', args=[self.profile.pk]),
            {'title': 'Python Developer'},
        )

        self.assertRedirects(
            response,
            reverse('profile_edit', args=[self.profile.pk]),
        )

        self.assertTrue(
            ProfileJobTitle.objects.filter(
                profile=self.profile,
                title='Python Developer',
            ).exists()
        )

    def test_career_field_creation(self):
        response = self.client.post(
            reverse('career_field_create', args=[self.profile.pk]),
            {'field_name': 'Software Development'},
        )

        self.assertRedirects(
            response,
            reverse('profile_edit', args=[self.profile.pk]),
        )

        self.assertTrue(
            ProfileCareerField.objects.filter(
                profile=self.profile,
                field_name='Software Development',
            ).exists()
        )

    def test_job_type_creation(self):
        response = self.client.post(
            reverse('job_type_create', args=[self.profile.pk]),
            {'job_type': 'INTERNSHIP'},
        )

        self.assertRedirects(
            response,
            reverse('profile_edit', args=[self.profile.pk]),
        )

        self.assertTrue(
            ProfileJobType.objects.filter(
                profile=self.profile,
                job_type='INTERNSHIP',
            ).exists()
        )

    def test_experience_level_creation(self):
        response = self.client.post(
            reverse('experience_level_create', args=[self.profile.pk]),
            {'experience_level': 'FRESHER'},
        )

        self.assertRedirects(
            response,
            reverse('profile_edit', args=[self.profile.pk]),
        )

        self.assertTrue(
            ProfileExperienceLevel.objects.filter(
                profile=self.profile,
                experience_level='FRESHER',
            ).exists()
        )

    def test_work_mode_creation(self):
        response = self.client.post(
            reverse('work_mode_create', args=[self.profile.pk]),
            {'work_mode': 'REMOTE'},
        )

        self.assertRedirects(
            response,
            reverse('profile_edit', args=[self.profile.pk]),
        )

        self.assertTrue(
            ProfileWorkMode.objects.filter(
                profile=self.profile,
                work_mode='REMOTE',
            ).exists()
        )

    def test_skill_creation(self):
        response = self.client.post(
            reverse('skill_create'),
            {'name': 'Django'},
        )

        self.assertRedirects(response, reverse('profile_list'))

        self.assertTrue(
            Skill.objects.filter(
                user=self.user,
                name='Django',
            ).exists()
        )

    def test_education_creation(self):
        response = self.client.post(
            reverse('education_create'),
            {
                'education_level': 'BACHELOR',
                'degree': 'B.Tech',
                'branch': 'Information Technology',
                'institution': 'Test University',
                'graduation_year': '2028',
                'status': 'PURSUING',
            },
        )

        self.assertRedirects(response, reverse('profile_list'))

        self.assertTrue(
            UserEducation.objects.filter(
                user=self.user,
                degree='B.Tech',
            ).exists()
        )

    def test_resume_upload(self):
        resume_file = SimpleUploadedFile(
            'resume.pdf',
            b'%PDF-1.4\nTest PDF content',
            content_type='application/pdf',
        )

        response = self.client.post(
            reverse('resume_upload'),
            {
                'resume_name': 'Backend Resume',
                'resume_file': resume_file,
                'is_default': False,
            },
        )

        self.assertRedirects(response, reverse('profile_list'))

        self.assertTrue(
            UserResume.objects.filter(
                user=self.user,
                resume_name='Backend Resume',
            ).exists()
        )

    def test_user_cannot_access_another_users_profile_location(self):
        location = ProfileLocation.objects.create(
            profile=self.other_profile,
            city='Delhi',
            country='India',
        )

        response = self.client.get(
            reverse(
                'location_edit',
                args=[self.other_profile.pk, location.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_access_another_users_skill(self):
        skill = Skill.objects.create(
            user=self.other_user,
            name='Java',
        )

        response = self.client.get(
            reverse('skill_edit', args=[skill.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_access_another_users_education(self):
        education = UserEducation.objects.create(
            user=self.other_user,
            education_level='BACHELOR',
            degree='B.Tech',
            branch='Computer Science',
            institution='Other University',
            graduation_year=2028,
            status='PURSUING',
        )

        response = self.client.get(
            reverse('education_edit', args=[education.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_access_another_users_resume(self):
        resume = UserResume.objects.create(
            user=self.other_user,
            resume_name='Other Resume',
            resume_file='resumes/other.pdf',
        )

        response = self.client.get(
            reverse('resume_edit', args=[resume.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_create_location_for_another_users_profile(self):
        response = self.client.post(
            reverse('location_create', args=[self.other_profile.pk]),
            {
                'city': 'Delhi',
                'country': 'India',
            },
        )

        self.assertEqual(response.status_code, 404)

        self.assertFalse(
            ProfileLocation.objects.filter(
                profile=self.other_profile,
            ).exists()
        )

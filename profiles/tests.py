from django.test import TestCase
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import UserResume, JobSearchProfile ,Skill, ProfileKeyword, ProfileLocation, ProfileJobTitle, ProfileJobType, ProfileExperienceLevel, ProfileWorkMode, ProfileCareerField, UserEducation
from django.urls import reverse
from django.test import Client
from io import BytesIO
from zipfile import ZipFile
from .forms import UserResumeForm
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
            
    def test_resume_accepts_docx_structure(self):
        user = User.objects.create_user(
            username='docx_test_user',
            password='testpassword123'
        )

        file_data = BytesIO()

        with ZipFile(file_data, 'w') as archive:
            archive.writestr('[Content_Types].xml', '<Types></Types>')
            archive.writestr('word/document.xml', '<document></document>')

        docx_file = SimpleUploadedFile(
            'resume.docx',
            file_data.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )

        resume = UserResume(
            user=user,
            resume_name='DOCX Resume',
            resume_file=docx_file
        )

        resume.full_clean()

    def test_resume_accepts_doc_signature(self):
        user = User.objects.create_user(
            username='doc_test_user',
            password='testpassword123'
        )

        doc_file = SimpleUploadedFile(
            'resume.doc',
            bytes.fromhex('D0CF11E0A1B11AE1'),
            content_type='application/msword'
        )

        resume = UserResume(
            user=user,
            resume_name='DOC Resume',
            resume_file=doc_file
        )

        resume.full_clean()

    def test_resume_accepts_pdf_signature(self):
        user = User.objects.create_user(
            username='pdf_test_user',
            password='testpassword123'
        )

        pdf_file = SimpleUploadedFile(
            'resume.pdf',
            b'%PDF-1.4\nTest PDF content',
            content_type='application/pdf'
        )

        resume = UserResume(
            user=user,
            resume_name='PDF Resume',
            resume_file=pdf_file
        )

        resume.full_clean()

    def test_resume_rejects_fake_pdf_file(self):
        user = User.objects.create_user(
            username='fake_pdf_user',
            password='testpassword123'
        )

        fake_pdf = SimpleUploadedFile(
            'resume.pdf',
            b'This is not a real PDF document',
            content_type='application/pdf'
        )

        resume = UserResume(
            user=user,
            resume_name='Fake PDF',
            resume_file=fake_pdf
        )

        with self.assertRaises(ValidationError):
            resume.full_clean()
            
    def test_non_default_resume_does_not_change_existing_default(self):
        user = User.objects.create_user(
            username='non_default_user',
            password='testpassword123'
        )

        old_resume = UserResume.objects.create(
            user=user,
            resume_name='Old Resume',
            resume_file='resumes/old_resume.pdf',
            is_default=True
        )

        new_file = SimpleUploadedFile(
            'second_resume.pdf',
            b'%PDF-1.4\nTest PDF content',
            content_type='application/pdf'
        )

        form = UserResumeForm(
            data={
                'resume_name': 'Second Resume',
            },
            files={'resume_file': new_file},
            user=user
        )

        self.assertTrue(form.is_valid(), form.errors)
        new_resume = form.save()

        old_resume.refresh_from_db()

        self.assertTrue(old_resume.is_default)
        self.assertFalse(new_resume.is_default)
        
        
        
        
    def test_default_switch_does_not_affect_other_users(self):
        user_one = User.objects.create_user(
            username='first_user',
            password='testpassword123'
        )

        user_two = User.objects.create_user(
            username='second_user',
            password='testpassword123'
        )

        other_users_resume = UserResume.objects.create(
            user=user_two,
            resume_name='Other User Resume',
            resume_file='resumes/other_resume.pdf',
            is_default=True
        )

        new_file = SimpleUploadedFile(
            'first_user_resume.pdf',
            b'%PDF-1.4\nTest PDF content',
            content_type='application/pdf'
        )

        form = UserResumeForm(
            data={
                'resume_name': 'First User Resume',
                'is_default': True,
            },
            files={'resume_file': new_file},
            user=user_one
        )

        self.assertTrue(form.is_valid(), form.errors)
        new_resume = form.save()

        other_users_resume.refresh_from_db()

        self.assertTrue(new_resume.is_default)
        self.assertTrue(other_users_resume.is_default)
        
        
    def test_user_can_download_own_resume(self):
        user = User.objects.create_user(
            username='download_user',
            password='testpass123'
        )

        resume = UserResume.objects.create(
            user=user,
            resume_name='My Resume',
            resume_file=SimpleUploadedFile(
                'my_resume.pdf',
                b'%PDF-1.4 Test PDF content',
                content_type='application/pdf'
            )
        )

        self.client.login(
            username='download_user',
            password='testpass123'
        )

        response = self.client.get(
            reverse('resume_download', args=[resume.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Disposition'].split(';')[0], 'attachment')


    def test_user_cannot_download_another_users_resume(self):
        owner = User.objects.create_user(
            username='resume_owner',
            password='testpass123'
        )

        other_user = User.objects.create_user(
            username='other_user',
            password='testpass123'
        )

        resume = UserResume.objects.create(
            user=owner,
            resume_name='Private Resume',
            resume_file=SimpleUploadedFile(
                'private_resume.pdf',
                b'%PDF-1.4 Test PDF content',
                content_type='application/pdf'
            )
        )

        self.client.login(
            username='other_user',
            password='testpass123'
        )

        response = self.client.get(
            reverse('resume_download', args=[resume.pk])
        )

        self.assertEqual(response.status_code, 404)


    def test_logged_out_user_cannot_download_resume(self):
        user = User.objects.create_user(
            username='logged_out_user',
            password='testpass123'
        )

        resume = UserResume.objects.create(
            user=user,
            resume_name='Private Resume',
            resume_file=SimpleUploadedFile(
                'private_resume.pdf',
                b'%PDF-1.4 Test PDF content',
                content_type='application/pdf'
            )
        )

        response = self.client.get(
            reverse('resume_download', args=[resume.pk])
        )

        self.assertEqual(response.status_code, 302)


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

class JobSearchProfileFormTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='formuser',
            password='testpassword123'
        )

        self.other_user = User.objects.create_user(
            username='otherformuser',
            password='testpassword123'
        )

        self.skill = Skill.objects.create(
            user=self.user,
            name='Python'
        )

        self.other_skill = Skill.objects.create(
            user=self.other_user,
            name='Java'
        )

        self.resume = UserResume.objects.create(
            user=self.user,
            resume_name='My Resume',
            resume_file='resumes/my_resume.pdf'
        )

        self.other_resume = UserResume.objects.create(
            user=self.other_user,
            resume_name='Other Resume',
            resume_file='resumes/other_resume.pdf'
        )

    def test_form_shows_only_own_skills(self):
        from .forms import JobSearchProfileForm

        form = JobSearchProfileForm(user=self.user)

        self.assertEqual(
            list(form.fields['skills'].queryset),
            [self.skill]
        )

    def test_form_shows_only_own_resumes(self):
        from .forms import JobSearchProfileForm

        form = JobSearchProfileForm(user=self.user)

        self.assertEqual(
            list(form.fields['preferred_resume'].queryset),
            [self.resume]
        )

    def test_form_rejects_another_users_skill(self):
        from .forms import JobSearchProfileForm

        form = JobSearchProfileForm(
            data={
                'profile_name': 'Python Developer',
                'skills': [self.other_skill.id],
            },
            user=self.user
        )

        self.assertFalse(form.is_valid())
        self.assertIn('skills', form.errors)

    def test_form_rejects_another_users_resume(self):
        from .forms import JobSearchProfileForm

        form = JobSearchProfileForm(
            data={
                'profile_name': 'Python Developer',
                'preferred_resume': self.other_resume.id,
            },
            user=self.user
        )

        self.assertFalse(form.is_valid())
        self.assertIn('preferred_resume', form.errors)

    def test_form_rejects_invalid_salary_range(self):
        from .forms import JobSearchProfileForm

        form = JobSearchProfileForm(
            data={
                'profile_name': 'Python Developer',
                'skills': [self.skill.id],
                'salary_currency': 'INR',
                'salary_period': 'MONTHLY',
                'salary_filter_mode': 'FLEXIBLE',
                'required_keyword_match': 'ANY',
                'salary_minimum': '30000',
                'salary_maximum': '20000',
            },
            user=self.user
        )

        self.assertFalse(form.is_valid())
        self.assertIn('salary_maximum', form.errors)

    def test_form_saves_profile_for_current_user(self):
        from .forms import JobSearchProfileForm

        form = JobSearchProfileForm(
            data={
                'profile_name': 'Python Developer',
                'skills': [self.skill.id],
                'salary_currency': 'INR',
                'salary_period': 'MONTHLY',
                'salary_filter_mode': 'FLEXIBLE',
                'required_keyword_match': 'ANY',
            },
            user=self.user
        )

        self.assertTrue(form.is_valid(), form.errors)

        profile = form.save()

        self.assertEqual(profile.user, self.user)
        self.assertIn(self.skill, profile.skills.all())


    def test_form_rejects_duplicate_profile_name(self):
        from .forms import JobSearchProfileForm

        JobSearchProfile.objects.create(
            user=self.user,
            profile_name='Python Developer'
        )

        form = JobSearchProfileForm(
            data={
                'profile_name': 'Python Developer',
            },
            user=self.user
        )

        self.assertFalse(form.is_valid())
        self.assertIn('profile_name', form.errors)


    def test_form_allows_same_name_for_different_users(self):
        from .forms import JobSearchProfileForm

        JobSearchProfile.objects.create(
            user=self.other_user,
            profile_name='Python Developer'
        )

        form = JobSearchProfileForm(
            data={
                'profile_name': 'Python Developer',
                'salary_currency': 'INR',
                'salary_period': 'MONTHLY',
                'salary_filter_mode': 'FLEXIBLE',
                'required_keyword_match': 'ANY',
            },
            user=self.user
        )

        self.assertTrue(form.is_valid(), form.errors)


    def test_form_trims_profile_name(self):
        from .forms import JobSearchProfileForm

        form = JobSearchProfileForm(
            data={
                'profile_name': '  Python Developer  ',
                'salary_currency': 'INR',
                'salary_period': 'MONTHLY',
                'salary_filter_mode': 'FLEXIBLE',
                'required_keyword_match': 'ANY',
            },
            user=self.user
        )

        self.assertTrue(form.is_valid(), form.errors)

        profile = form.save()

        self.assertEqual(profile.profile_name, 'Python Developer')


    def test_form_rejects_whitespace_only_profile_name(self):
        from .forms import JobSearchProfileForm

        form = JobSearchProfileForm(
            data={
                'profile_name': '     ',
                'salary_currency': 'INR',
                'salary_period': 'MONTHLY',
                'salary_filter_mode': 'FLEXIBLE',
                'required_keyword_match': 'ANY',
            },
            user=self.user
        )

        self.assertFalse(form.is_valid())
        self.assertIn('profile_name', form.errors)



class JobSearchProfileViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='viewuser',
            password='testpassword123'
        )

        self.other_user = User.objects.create_user(
            username='otherviewuser',
            password='testpassword123'
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name='Python Developer'
        )

        self.other_profile = JobSearchProfile.objects.create(
            user=self.other_user,
            profile_name='Django Developer'
        )

        self.client.login(
            username='viewuser',
            password='testpassword123'
        )

    def test_profile_list_shows_only_own_profiles(self):
        response = self.client.get(reverse('profile_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Python Developer')
        self.assertNotContains(response, 'Django Developer')

    def test_user_cannot_edit_another_users_profile(self):
        response = self.client.get(
            reverse(
                'profile_edit',
                kwargs={'pk': self.other_profile.pk}
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_delete_another_users_profile(self):
        response = self.client.get(
            reverse(
                'profile_delete',
                kwargs={'pk': self.other_profile.pk}
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_profile_creation_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse('profile_create'))

        self.assertEqual(response.status_code, 302)

    def test_profile_create_page_loads(self):
        response = self.client.get(reverse('profile_create'))

        self.assertEqual(response.status_code, 200)

    def test_user_can_create_profile(self):
        response = self.client.post(
            reverse('profile_create'),
            {
                'profile_name': 'Backend Developer',
                'salary_currency': 'INR',
                'salary_period': 'MONTHLY',
                'salary_filter_mode': 'FLEXIBLE',
                'required_keyword_match': 'ANY',
            }
        )

        self.assertEqual(response.status_code, 302)

        profile = JobSearchProfile.objects.get(
            user=self.user,
            profile_name='Backend Developer'
        )

        self.assertEqual(profile.user, self.user)

    def test_profile_creation_rejects_duplicate_name(self):
        response = self.client.post(
            reverse('profile_create'),
            {
                'profile_name': 'Python Developer',
                'salary_currency': 'INR',
                'salary_period': 'MONTHLY',
                'salary_filter_mode': 'FLEXIBLE',
                'required_keyword_match': 'ANY',
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            JobSearchProfile.objects.filter(
                user=self.user,
                profile_name='Python Developer'
            ).count(),
            1
        )
    def test_profile_edit_page_loads(self):
        self.client.login(
            username='user1',
            password='testpass123'
        )

        response = self.client.get(
            reverse('profile_edit', args=[self.profile.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'profile_name')


    def test_user_can_update_own_profile(self):
        self.client.login(
            username='user1',
            password='testpass123'
        )

        response = self.client.post(
            reverse('profile_edit', args=[self.profile.pk]),
            {
                'profile_name': 'Updated Python Developer',
                'salary_currency': 'INR',
                'salary_period': 'MONTHLY',
                'salary_filter_mode': 'FLEXIBLE',
                'required_keyword_match': 'ANY',
                'allow_unpaid': False,
                'is_active': True,
            }
        )

        self.assertRedirects(response, reverse('profile_list'))

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.profile_name,
            'Updated Python Developer'
        )

        self.assertEqual(
            JobSearchProfile.objects.filter(user=self.user).count(),
            1
        )


    def test_user_cannot_update_another_users_profile(self):
        self.client.login(
            username='user1',
            password='testpass123'
        )

        response = self.client.post(
            reverse('profile_edit', args=[self.other_profile.pk]),
            data=
            {
                'profile_name': 'Hacked Profile',
                'salary_currency': 'INR',
                'salary_period': 'MONTHLY',
                'salary_filter_mode': 'FLEXIBLE',
                'required_keyword_match': 'ANY',
                'allow_unpaid': False,
                'is_active': True,
            }
        )

        self.assertEqual(response.status_code, 404)

        self.other_profile.refresh_from_db()

        self.assertNotEqual(
            self.other_profile.profile_name,
            'Hacked Profile'
        )


    def test_profile_delete_confirmation_page_loads(self):
        response = self.client.get(
            reverse('profile_delete', args=[self.profile.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Python Developer')

    def test_user_can_delete_own_profile(self):
        response = self.client.post(
            reverse('profile_delete', args=[self.profile.pk])
        )

        self.assertRedirects(response, reverse('profile_list'))

        self.assertFalse(
            JobSearchProfile.objects.filter(
                pk=self.profile.pk
            ).exists()
        )

    def test_get_request_does_not_delete_profile(self):
        response = self.client.get(
            reverse('profile_delete', args=[self.profile.pk])
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            JobSearchProfile.objects.filter(
                pk=self.profile.pk
            ).exists()
        )

    def test_user_cannot_delete_another_users_profile(self):
        response = self.client.post(
            reverse('profile_delete', args=[self.other_profile.pk])
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            JobSearchProfile.objects.filter(
                pk=self.other_profile.pk
            ).exists()
        )



class ProfileKeywordViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='keyword_user',
            password='testpassword123'
        )

        self.other_user = User.objects.create_user(
            username='other_keyword_user',
            password='testpassword123'
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name='Python Developer'
        )

        self.other_profile = JobSearchProfile.objects.create(
            user=self.other_user,
            profile_name='Django Developer'
        )

        self.keyword = ProfileKeyword.objects.create(
            profile=self.profile,
            keyword='Django',
            keyword_type='REQUIRED'
        )

        self.client.login(
            username='keyword_user',
            password='testpassword123'
        )

    def test_user_can_create_keyword(self):
        response = self.client.post(
            reverse(
                'keyword_create',
                kwargs={'profile_pk': self.profile.pk}
            ),
            {
                'keyword': 'Python',
                'keyword_type': 'REQUIRED',
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            ProfileKeyword.objects.filter(
                profile=self.profile,
                keyword='Python'
            ).exists()
        )

    def test_user_can_edit_keyword(self):
        response = self.client.post(
            reverse(
                'keyword_edit',
                kwargs={
                    'profile_pk': self.profile.pk,
                    'keyword_pk': self.keyword.pk,
                }
            ),
            {
                'keyword': 'Django REST Framework',
                'keyword_type': 'PREFERRED',
            }
        )

        self.assertEqual(response.status_code, 302)

        self.keyword.refresh_from_db()

        self.assertEqual(
            self.keyword.keyword,
            'Django REST Framework'
        )

        self.assertEqual(
            self.keyword.keyword_type,
            'PREFERRED'
        )

    def test_user_can_delete_keyword(self):
        response = self.client.post(
            reverse(
                'keyword_delete',
                kwargs={
                    'profile_pk': self.profile.pk,
                    'keyword_pk': self.keyword.pk,
                }
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            ProfileKeyword.objects.filter(
                pk=self.keyword.pk
            ).exists()
        )

    def test_user_cannot_access_another_users_keyword(self):
        other_keyword = ProfileKeyword.objects.create(
            profile=self.other_profile,
            keyword='Java',
            keyword_type='REQUIRED'
        )

        response = self.client.get(
            reverse(
                'keyword_edit',
                kwargs={
                    'profile_pk': self.profile.pk,
                    'keyword_pk': other_keyword.pk,
                }
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_manage_another_users_profile_keywords(self):
        response = self.client.post(
            reverse(
                'keyword_create',
                kwargs={'profile_pk': self.other_profile.pk}
            ),
            {
                'keyword': 'Python',
                'keyword_type': 'REQUIRED',
            }
        )

        self.assertEqual(response.status_code, 404)


    
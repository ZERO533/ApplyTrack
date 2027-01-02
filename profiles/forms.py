
from django import forms
from django.db import transaction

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


class JobSearchProfileForm(forms.ModelForm):

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)

        self.user = user

        self.fields['skills'].queryset = Skill.objects.filter(
            user=user
        )

        self.fields['preferred_resume'].queryset = UserResume.objects.filter(
            user=user
        )

    class Meta:
        model = JobSearchProfile
        fields = [
            'profile_name',
            'skills',
            'salary_minimum',
            'salary_maximum',
            'salary_currency',
            'salary_period',
            'salary_filter_mode',
            'preferred_resume',
            'required_keyword_match',
            'allow_unpaid',
            'is_active',
        ]

    def clean_profile_name(self):
        profile_name = self.cleaned_data.get('profile_name', '').strip()

        existing_profiles = JobSearchProfile.objects.filter(
            user=self.user,
            profile_name__iexact=profile_name,
        )

        if self.instance.pk:
            existing_profiles = existing_profiles.exclude(
                pk=self.instance.pk
            )

        if existing_profiles.exists():
            raise forms.ValidationError(
                'You already have a profile with this name.'
            )

        return profile_name

    def clean(self):
        cleaned_data = super().clean()

        minimum = cleaned_data.get('salary_minimum')
        maximum = cleaned_data.get('salary_maximum')

        if (
            minimum is not None
            and maximum is not None
            and maximum < minimum
        ):
            self.add_error(
                'salary_maximum',
                'Maximum salary cannot be less than minimum salary.'
            )

        return cleaned_data

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.user = self.user

        if commit:
            profile.save()
            self.save_m2m()

        return profile


class SkillForm(forms.ModelForm):

    class Meta:
        model = Skill
        fields = ['name']

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_name(self):
        name = self.cleaned_data['name'].strip()

        if Skill.objects.filter(
            user=self.user,
            name__iexact=name,
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                'You already have this skill.'
            )

        return name

    def save(self, commit=True):
        skill = super().save(commit=False)
        skill.user = self.user

        if commit:
            skill.save()

        return skill


class ProfileKeywordForm(forms.ModelForm):

    class Meta:
        model = ProfileKeyword
        fields = [
            'keyword',
            'keyword_type',
        ]

    def clean_keyword(self):
        keyword = self.cleaned_data['keyword'].strip()

        if not keyword:
            raise forms.ValidationError(
                'Keyword cannot be empty.'
            )

        return keyword


class ProfileLocationForm(forms.ModelForm):

    class Meta:
        model = ProfileLocation
        fields = [
            'city',
            'country',
            'is_remote',
            'is_international',
        ]

    def clean_city(self):
        return self.cleaned_data.get('city', '').strip()

    def clean_country(self):
        country = self.cleaned_data['country'].strip()

        if not country:
            raise forms.ValidationError(
                'Country cannot be empty.'
            )

        return country


class ProfileJobTitleForm(forms.ModelForm):

    class Meta:
        model = ProfileJobTitle
        fields = ['title']

    def clean_title(self):
        title = self.cleaned_data['title'].strip()

        if not title:
            raise forms.ValidationError(
                'Job title cannot be empty.'
            )

        return title


class ProfileCareerFieldForm(forms.ModelForm):

    class Meta:
        model = ProfileCareerField
        fields = ['field_name']

    def clean_field_name(self):
        field_name = self.cleaned_data['field_name'].strip()

        if not field_name:
            raise forms.ValidationError(
                'Career field cannot be empty.'
            )

        return field_name


class ProfileJobTypeForm(forms.ModelForm):

    class Meta:
        model = ProfileJobType
        fields = ['job_type']


class ProfileExperienceLevelForm(forms.ModelForm):

    class Meta:
        model = ProfileExperienceLevel
        fields = ['experience_level']


class ProfileWorkModeForm(forms.ModelForm):

    class Meta:
        model = ProfileWorkMode
        fields = ['work_mode']


class UserEducationForm(forms.ModelForm):

    class Meta:
        model = UserEducation
        fields = [
            'education_level',
            'degree',
            'branch',
            'institution',
            'graduation_year',
            'status',
        ]

    def clean_degree(self):
        degree = self.cleaned_data['degree'].strip()

        if not degree:
            raise forms.ValidationError(
                'Degree cannot be empty.'
            )

        return degree

    def clean_institution(self):
        institution = self.cleaned_data['institution'].strip()

        if not institution:
            raise forms.ValidationError(
                'Institution cannot be empty.'
            )

        return institution

    def clean_graduation_year(self):
        year = self.cleaned_data.get('graduation_year')

        if year is not None and year < 1950:
            raise forms.ValidationError(
                'Graduation year cannot be earlier than 1950.'
            )

        return year


class UserResumeForm(forms.ModelForm):

    class Meta:
        model = UserResume
        fields = [
            'resume_name',
            'resume_file',
            'is_default',
        ]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_resume_name(self):
        resume_name = self.cleaned_data['resume_name'].strip()

        if not resume_name:
            raise forms.ValidationError(
                'Resume name cannot be empty.'
            )

        if UserResume.objects.filter(
            user=self.user,
            resume_name__iexact=resume_name,
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                'You already have a resume with this name.'
            )

        return resume_name

    def save(self, commit=True):
        resume = super().save(commit=False)
        resume.user = self.user

        if commit:
            with transaction.atomic():

                if resume.is_default:
                    UserResume.objects.filter(
                        user=self.user,
                        is_default=True,
                    ).exclude(
                        pk=resume.pk
                    ).update(is_default=False)

                resume.save()

        return resume

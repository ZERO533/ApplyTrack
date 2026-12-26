
from django import forms
from django.db import transaction

from .models import (
    JobSearchProfile,
    Skill,
    UserResume,
)


class JobSearchProfileForm(forms.ModelForm):

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)

        self.user = user

        # Show only the current user's skills.
        self.fields['skills'].queryset = Skill.objects.filter(
            user=user
        )

        # Show only the current user's resumes.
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
        profile_name = self.cleaned_data.get('profile_name')

        if profile_name:
            profile_name = profile_name.strip()

            existing_profiles = JobSearchProfile.objects.filter(
                user=self.user,
                profile_name__iexact=profile_name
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

    def save(self, commit=True):
        resume = super().save(commit=False)

        resume.user = self.user

        if commit:
            with transaction.atomic():

                if resume.is_default:
                    UserResume.objects.filter(
                        user=self.user,
                        is_default=True
                    ).exclude(
                        pk=resume.pk
                    ).update(is_default=False)

                resume.save()

        return resume
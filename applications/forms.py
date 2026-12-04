
from django import forms
from .models import JobApplication


class JobApplicationForm(forms.ModelForm):

    class Meta:
        model = JobApplication
        fields = [
            'company_name',
            'job_title',
            'job_description',
            'job_url',
            'application_date',
            'status',
            'notes',
        ]

        widgets = {
            'application_date': forms.DateInput(
                attrs={'type': 'date'}
            ),
            'company_name': forms.TextInput(
                attrs={
                    'id': 'company-name-input',
                    'autocomplete': 'off',
                }
            ),
        }

        labels = {
            'company_name': 'Company Name',
            'job_title': 'Job Title',
            'job_description': 'Job Description',
            'job_url': 'Job Posting URL',
            'application_date': 'Date Applied',
            'status': 'Application Status',
            'notes': 'Personal Notes',
        }

        help_texts = {
            'job_url': 'Paste the link to the original job posting.',
            'application_date': 'Select the date you submitted your application.',
            'notes': 'Add interview details, recruiter information, or reminders.',
        }

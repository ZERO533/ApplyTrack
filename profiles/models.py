
from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
import zipfile
from io import BytesIO


class JobSearchProfile(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='job_search_profiles'
    )

    profile_name = models.CharField(max_length=100)

    skills = models.ManyToManyField(
        'Skill',
        blank=True,
        related_name='profiles'
    )

    salary_minimum = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    salary_maximum = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    salary_currency = models.CharField(
        max_length=10,
        default='INR'
    )

    salary_period = models.CharField(
        max_length=10,
        choices=[
            ('MONTHLY', 'Monthly'),
            ('YEARLY', 'Yearly'),
            ('HOURLY', 'Hourly'),
        ],
        default='MONTHLY'
    )

    salary_filter_mode = models.CharField(
        max_length=10,
        choices=[
            ('STRICT', 'Strict'),
            ('FLEXIBLE', 'Flexible'),
        ],
        default='FLEXIBLE'
    )

    preferred_resume = models.ForeignKey(
        'UserResume',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='preferred_by_profiles'
    )

    required_keyword_match = models.CharField(
        max_length=5,
        choices=[
            ('ALL', 'All keywords'),
            ('ANY', 'Any keyword'),
        ],
        default='ANY'
    )

    allow_unpaid = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(salary_minimum__isnull=True)
                    | models.Q(salary_maximum__isnull=True)
                    | models.Q(
                        salary_maximum__gte=models.F('salary_minimum')
                    )
                ),
                name='valid_profile_salary_range'
            ),
            models.UniqueConstraint(
                fields=['user', 'profile_name'],
                name='unique_profile_name_per_user'
            )
        ]

    def clean(self):
        super().clean()

        errors = {}

        if self.preferred_resume_id:
            if self.preferred_resume.user_id != self.user_id:
                errors['preferred_resume'] = (
                    'You can only select your own resume.'
                )

        if self.pk:
            invalid_skills = self.skills.exclude(
                user_id=self.user_id
            )

            if invalid_skills.exists():
                errors['skills'] = (
                    'You can only select your own skills.'
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.profile_name


class Skill(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='skills'
    )

    name = models.CharField(max_length=100)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name'],
                name='unique_skill_per_user'
            )
        ]

    def __str__(self):
        return self.name


class ProfileKeyword(models.Model):

    KEYWORD_TYPES = [
        ('REQUIRED', 'Required'),
        ('PREFERRED', 'Preferred'),
        ('EXCLUDED', 'Excluded'),
    ]

    profile = models.ForeignKey(
        JobSearchProfile,
        on_delete=models.CASCADE,
        related_name='keywords'
    )

    keyword = models.CharField(max_length=100)

    keyword_type = models.CharField(
        max_length=10,
        choices=KEYWORD_TYPES
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'keyword'],
                name='unique_keyword_per_profile'
            )
        ]

    def __str__(self):
        return f"{self.keyword} ({self.keyword_type})"


class ProfileLocation(models.Model):

    profile = models.ForeignKey(
        JobSearchProfile,
        on_delete=models.CASCADE,
        related_name='locations'
    )

    city = models.CharField(max_length=100, blank=True)

    country = models.CharField(max_length=100)

    is_remote = models.BooleanField(default=False)

    is_international = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'profile',
                    'city',
                    'country',
                    'is_remote',
                    'is_international'
                ],
                name='unique_location_per_profile'
            )
        ]

    def __str__(self):
        if self.is_remote:
            return f"Remote - {self.country}"

        return f"{self.city}, {self.country}"


class ProfileJobTitle(models.Model):

    profile = models.ForeignKey(
        JobSearchProfile,
        on_delete=models.CASCADE,
        related_name='job_titles'
    )

    title = models.CharField(max_length=150)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'title'],
                name='unique_job_title_per_profile'
            )
        ]

    def __str__(self):
        return self.title


class ProfileJobType(models.Model):

    JOB_TYPES = [
        ('INTERNSHIP', 'Internship'),
        ('FULL_TIME', 'Full-time'),
        ('PART_TIME', 'Part-time'),
        ('CONTRACT', 'Contract'),
        ('FREELANCE', 'Freelance'),
        ('APPRENTICESHIP', 'Apprenticeship'),
    ]

    profile = models.ForeignKey(
        JobSearchProfile,
        on_delete=models.CASCADE,
        related_name='job_types'
    )

    job_type = models.CharField(
        max_length=20,
        choices=JOB_TYPES
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'job_type'],
                name='unique_job_type_per_profile'
            )
        ]

    def __str__(self):
        return self.get_job_type_display()


class ProfileExperienceLevel(models.Model):

    EXPERIENCE_LEVELS = [
        ('STUDENT', 'Student'),
        ('FRESHER', 'Fresher'),
        ('ENTRY', 'Entry-level'),
        ('JUNIOR', 'Junior'),
        ('MID', 'Mid-level'),
        ('SENIOR', 'Senior'),
    ]

    profile = models.ForeignKey(
        JobSearchProfile,
        on_delete=models.CASCADE,
        related_name='experience_levels'
    )

    experience_level = models.CharField(
        max_length=10,
        choices=EXPERIENCE_LEVELS
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'experience_level'],
                name='unique_experience_per_profile'
            )
        ]

    def __str__(self):
        return self.get_experience_level_display()


class ProfileWorkMode(models.Model):

    WORK_MODES = [
        ('REMOTE', 'Remote'),
        ('HYBRID', 'Hybrid'),
        ('ONSITE', 'On-site'),
    ]

    profile = models.ForeignKey(
        JobSearchProfile,
        on_delete=models.CASCADE,
        related_name='work_modes'
    )

    work_mode = models.CharField(
        max_length=10,
        choices=WORK_MODES
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'work_mode'],
                name='unique_work_mode_per_profile'
            )
        ]

    def __str__(self):
        return self.get_work_mode_display()


class ProfileCareerField(models.Model):

    profile = models.ForeignKey(
        JobSearchProfile,
        on_delete=models.CASCADE,
        related_name='career_fields'
    )

    field_name = models.CharField(max_length=100)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'field_name'],
                name='unique_career_field_per_profile'
            )
        ]

    def __str__(self):
        return self.field_name


class UserEducation(models.Model):

    EDUCATION_LEVELS = [
        ('DIPLOMA', 'Diploma'),
        ('BACHELOR', 'Bachelor'),
        ('MASTER', 'Master'),
        ('PHD', 'PhD'),
        ('OTHER', 'Other'),
    ]

    EDUCATION_STATUS = [
        ('PURSUING', 'Pursuing'),
        ('COMPLETED', 'Completed'),
        ('DROPPED', 'Dropped'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='educations'
    )

    education_level = models.CharField(
        max_length=20,
        choices=EDUCATION_LEVELS
    )

    degree = models.CharField(max_length=150)

    branch = models.CharField(max_length=150, blank=True)

    institution = models.CharField(max_length=200)

    graduation_year = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=15,
        choices=EDUCATION_STATUS
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(graduation_year__isnull=True)
                    | models.Q(graduation_year__gte=1950)
                ),
                name='valid_education_graduation_year'
            )
        ]

    def __str__(self):
        return f"{self.degree} - {self.institution}"


def validate_resume_size(file):
    max_size = 5 * 1024 * 1024

    if file.size > max_size:
        raise ValidationError(
            'Resume file must be 5 MB or smaller.'
        )
def validate_resume_file_type(file):
    file.seek(0)

    file_header = file.read(8)

    file.seek(0)

    # Check PDF signature
    if file_header.startswith(b"%PDF-"):
        return

    # Check DOC signature
    if file_header.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
        return

    # Check DOCX structure
    try:
        file_content = file.read()
        file.seek(0)

        with zipfile.ZipFile(BytesIO(file_content)) as archive:
            required_files = {
                "[Content_Types].xml",
                "word/document.xml",
            }

            if required_files.issubset(set(archive.namelist())):
                return

    except (zipfile.BadZipFile, OSError):
        pass

    raise ValidationError(
        "The uploaded file is not a valid PDF, DOC, or DOCX document."
    )

class UserResume(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='resumes'
    )

    resume_name = models.CharField(max_length=100)

    resume_file = models.FileField(
        upload_to='resumes/',
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'doc', 'docx']
            ),
            validate_resume_size,
            validate_resume_file_type,
        ]
    )

    is_default = models.BooleanField(default=False)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(is_default=True),
                name='one_default_resume_per_user'
            ),
            models.UniqueConstraint(
                fields=['user', 'resume_name'],
                name='unique_resume_name_per_user'
            ),
        ]

    def clean(self):
        super().clean()

        if self.resume_name and not self.resume_name.strip():
            raise ValidationError({
                'resume_name': (
                    'Resume name cannot contain only spaces.'
                )
            })

    def __str__(self):
        return self.resume_name

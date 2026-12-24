from django.conf import settings
from django.db import models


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

    def __str__(self):
        return self.get_work_mode_display()
    
class ProfileCareerField(models.Model):

    profile = models.ForeignKey(
        JobSearchProfile,
        on_delete=models.CASCADE,
        related_name='career_fields'
    )

    field_name = models.CharField(max_length=100)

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

    def __str__(self):
        return f"{self.degree} - {self.institution}"


class UserResume(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='resumes'
    )

    resume_name = models.CharField(max_length=100)

    resume_file = models.FileField(
        upload_to='resumes/'
    )

    is_default = models.BooleanField(default=False)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.resume_name

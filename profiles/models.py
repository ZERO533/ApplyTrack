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
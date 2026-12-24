
from django.contrib import admin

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

admin.site.register(JobSearchProfile)
admin.site.register(Skill)
admin.site.register(ProfileKeyword)
admin.site.register(ProfileLocation)
admin.site.register(ProfileJobTitle)
admin.site.register(ProfileJobType)
admin.site.register(ProfileExperienceLevel)
admin.site.register(ProfileWorkMode)
admin.site.register(ProfileCareerField)
admin.site.register(UserEducation)
admin.site.register(UserResume)

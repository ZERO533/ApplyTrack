from django.contrib import admin
from .models import (
    JobSearchProfile,
    Skill,
    ProfileKeyword,
    ProfileLocation
)

admin.site.register(JobSearchProfile)
admin.site.register(Skill)
admin.site.register(ProfileKeyword)
admin.site.register(ProfileLocation)
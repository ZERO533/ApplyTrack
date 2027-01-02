
from django.urls import path

from . import views


urlpatterns = [
    # Job Search Profile
    path('', views.profile_list, name='profile_list'),
    path('create/', views.profile_create, name='profile_create'),
    path('<int:pk>/edit/', views.profile_edit, name='profile_edit'),
    path('<int:pk>/delete/', views.profile_delete, name='profile_delete'),

    # Keywords
    path(
        '<int:profile_pk>/keywords/create/',
        views.keyword_create,
        name='keyword_create',
    ),
    path(
        '<int:profile_pk>/keywords/<int:keyword_pk>/edit/',
        views.keyword_edit,
        name='keyword_edit',
    ),
    path(
        '<int:profile_pk>/keywords/<int:keyword_pk>/delete/',
        views.keyword_delete,
        name='keyword_delete',
    ),

    # Locations
    path(
        '<int:profile_pk>/locations/create/',
        views.location_create,
        name='location_create',
    ),
    path(
        '<int:profile_pk>/locations/<int:location_pk>/edit/',
        views.location_edit,
        name='location_edit',
    ),
    path(
        '<int:profile_pk>/locations/<int:location_pk>/delete/',
        views.location_delete,
        name='location_delete',
    ),

    # Job Titles
    path(
        '<int:profile_pk>/job-titles/create/',
        views.job_title_create,
        name='job_title_create',
    ),
    path(
        '<int:profile_pk>/job-titles/<int:job_title_pk>/edit/',
        views.job_title_edit,
        name='job_title_edit',
    ),
    path(
        '<int:profile_pk>/job-titles/<int:job_title_pk>/delete/',
        views.job_title_delete,
        name='job_title_delete',
    ),

    # Career Fields
    path(
        '<int:profile_pk>/career-fields/create/',
        views.career_field_create,
        name='career_field_create',
    ),
    path(
        '<int:profile_pk>/career-fields/<int:career_field_pk>/edit/',
        views.career_field_edit,
        name='career_field_edit',
    ),
    path(
        '<int:profile_pk>/career-fields/<int:career_field_pk>/delete/',
        views.career_field_delete,
        name='career_field_delete',
    ),

    # Job Types
    path(
        '<int:profile_pk>/job-types/create/',
        views.job_type_create,
        name='job_type_create',
    ),
    path(
        '<int:profile_pk>/job-types/<int:job_type_pk>/edit/',
        views.job_type_edit,
        name='job_type_edit',
    ),
    path(
        '<int:profile_pk>/job-types/<int:job_type_pk>/delete/',
        views.job_type_delete,
        name='job_type_delete',
    ),

    # Experience Levels
    path(
        '<int:profile_pk>/experience-levels/create/',
        views.experience_level_create,
        name='experience_level_create',
    ),
    path(
        '<int:profile_pk>/experience-levels/<int:experience_level_pk>/edit/',
        views.experience_level_edit,
        name='experience_level_edit',
    ),
    path(
        '<int:profile_pk>/experience-levels/<int:experience_level_pk>/delete/',
        views.experience_level_delete,
        name='experience_level_delete',
    ),

    # Work Modes
    path(
        '<int:profile_pk>/work-modes/create/',
        views.work_mode_create,
        name='work_mode_create',
    ),
    path(
        '<int:profile_pk>/work-modes/<int:work_mode_pk>/edit/',
        views.work_mode_edit,
        name='work_mode_edit',
    ),
    path(
        '<int:profile_pk>/work-modes/<int:work_mode_pk>/delete/',
        views.work_mode_delete,
        name='work_mode_delete',
    ),

    # Skills
    path('skills/create/', views.skill_create, name='skill_create'),
    path(
        'skills/<int:skill_pk>/edit/',
        views.skill_edit,
        name='skill_edit',
    ),
    path(
        'skills/<int:skill_pk>/delete/',
        views.skill_delete,
        name='skill_delete',
    ),

    # Education
    path(
        'education/create/',
        views.education_create,
        name='education_create',
    ),
    path(
        'education/<int:education_pk>/edit/',
        views.education_edit,
        name='education_edit',
    ),
    path(
        'education/<int:education_pk>/delete/',
        views.education_delete,
        name='education_delete',
    ),

    # Resumes
    path('resumes/upload/', views.resume_upload, name='resume_upload'),
    path(
        'resumes/<int:pk>/edit/',
        views.resume_edit,
        name='resume_edit',
    ),
    path(
        'resumes/<int:pk>/delete/',
        views.resume_delete,
        name='resume_delete',
    ),
    path(
        'resumes/<int:pk>/download/',
        views.resume_download,
        name='resume_download',
    ),
]

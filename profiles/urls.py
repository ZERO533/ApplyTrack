
from django.urls import path

from . import views


urlpatterns = [
    path('', views.profile_list, name='profile_list'),
    path('create/', views.profile_create, name='profile_create'),
    path('<int:pk>/edit/', views.profile_edit, name='profile_edit'),
    path('<int:pk>/delete/', views.profile_delete, name='profile_delete'),
    path('resumes/upload/', views.resume_upload, name='resume_upload'),
    path('resumes/<int:pk>/download/',views.resume_download,name='resume_download'),
]


from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('add/', views.add_application, name='add_application'),
    path('edit/<int:pk>/', views.update_application, name='update_application'),
    path('delete/<int:pk>/', views.delete_application, name='delete_application'),

    path(
        'company-suggestions/',
        views.company_suggestions,
        name='company_suggestions'
    ),

    path(
        'select-company/',
        views.select_company,
        name='select_company'
    ),
]

from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.GrapheneLoginView.as_view(), name='login'),
    path('logout/', views.GrapheneLogoutView.as_view(), name='logout'),
    path('', views.role_redirect, name='role_redirect'),
    path('dashboard/patient/', views.patient_dashboard, name='patient_dashboard'),
    path('dashboard/clinician/', views.clinician_dashboard, name='clinician_dashboard'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/admin/upload/', views.admin_upload, name='admin_upload'),
    path('dashboard/admin/create-user/', views.admin_create_user, name='admin_create_user'),
]

from django.urls import path

from reports import views

app_name = 'reports'

urlpatterns = [
    path('patient/<int:patient_id>/daily/', views.daily_report, name='daily_report'),
]

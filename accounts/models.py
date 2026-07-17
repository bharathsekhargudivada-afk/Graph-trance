from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        PATIENT = 'PATIENT', 'Patient'
        CLINICIAN = 'CLINICIAN', 'Clinician'
        ADMIN = 'ADMIN', 'Admin'

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.PATIENT)
    sensor_user_id = models.CharField(max_length=8, blank=True, help_text='Maps to CSV filename prefix')

    def __str__(self):
        return f'{self.username} ({self.role})'


class ClinicianProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='clinician_profile')
    title = models.CharField(max_length=100, blank=True)
    department = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f'Clinician: {self.user.get_full_name() or self.user.username}'

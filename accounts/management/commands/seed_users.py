from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from accounts.models import ClinicianProfile
from patients.models import PatientProfile

User = get_user_model()

SENSOR_IDS = [
    '1c0fd777',
    '71e66ab3',
    'd13043b3',
    '543d4676',
    'de0e9b2c',
]

DEFAULT_PASSWORD = 'graphene123'


class Command(BaseCommand):
    help = 'Seed admin, clinician, and patient users mapped to GTLB sensor IDs'

    def handle(self, *args, **options):
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@graphenetrace.local',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password(DEFAULT_PASSWORD)
            admin_user.save()
            self.stdout.write(self.style.SUCCESS('Created admin user'))
        else:
            self.stdout.write('Admin user already exists')

        clinician, created = User.objects.get_or_create(
            username='clinician',
            defaults={
                'email': 'clinician@graphenetrace.local',
                'role': User.Role.CLINICIAN,
                'first_name': 'Sarah',
                'last_name': 'Mitchell',
            },
        )
        if created:
            clinician.set_password(DEFAULT_PASSWORD)
            clinician.save()
            ClinicianProfile.objects.create(user=clinician, title='Dr', department='Pressure Care')
            self.stdout.write(self.style.SUCCESS('Created clinician user'))
        else:
            self.stdout.write('Clinician user already exists')

        for index, sensor_id in enumerate(SENSOR_IDS, start=1):
            username = f'patient{index}'
            patient, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@graphenetrace.local',
                    'role': User.Role.PATIENT,
                    'sensor_user_id': sensor_id,
                    'first_name': f'Patient',
                    'last_name': str(index),
                },
            )
            if created:
                patient.set_password(DEFAULT_PASSWORD)
                patient.save()
                PatientProfile.objects.create(user=patient, clinician=clinician)
                self.stdout.write(self.style.SUCCESS(f'Created {username} ({sensor_id})'))
            else:
                if not patient.sensor_user_id:
                    patient.sensor_user_id = sensor_id
                    patient.save(update_fields=['sensor_user_id'])
                PatientProfile.objects.get_or_create(user=patient, defaults={'clinician': clinician})
                self.stdout.write(f'{username} already exists')

        self.stdout.write(self.style.SUCCESS(f'Default password for all users: {DEFAULT_PASSWORD}'))

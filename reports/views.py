from datetime import date

from django.contrib.auth import get_user_model
from django.http import FileResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from reports.pdf_builder import build_daily_report_pdf

UserModel = get_user_model()


def _can_access_patient(user, patient):
    if user.role == User.Role.ADMIN:
        return True
    if user.role == User.Role.PATIENT and user.pk == patient.pk:
        return True
    if user.role == User.Role.CLINICIAN:
        profile = getattr(patient, 'patient_profile', None)
        return profile and profile.clinician_id == user.pk
    return False


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def daily_report(request, patient_id):
    patient = get_object_or_404(UserModel, pk=patient_id, role=User.Role.PATIENT)
    if not _can_access_patient(request.user, patient):
        return HttpResponseForbidden()

    date_str = request.GET.get('date')
    if date_str:
        report_date = date.fromisoformat(date_str)
    else:
        from sensors.models import PressureSession
        latest = PressureSession.objects.filter(patient=patient).order_by('-date').first()
        if not latest:
            return Response({'detail': 'No sessions for patient'}, status=status.HTTP_404_NOT_FOUND)
        report_date = latest.date

    pdf_buffer = build_daily_report_pdf(patient, report_date)
    filename = f'graphene_trace_report_{patient.username}_{report_date}.pdf'
    return FileResponse(pdf_buffer, as_attachment=True, filename=filename, content_type='application/pdf')

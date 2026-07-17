from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Avg, Max
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import IsClinicianOrAdmin, IsPatient
from analytics.heatmap import build_heatmap_json
from comments.models import Comment, Reply
from comments.serializers import CommentSerializer, ReplySerializer
from sensors.models import Alert, Metric, PressureFrame, PressureSession
from sensors.serializers import AlertSerializer, FrameListSerializer, MetricTimeseriesSerializer

UserModel = get_user_model()

RANGE_MAP = {
    '1h': timedelta(hours=1),
    '6h': timedelta(hours=6),
    '24h': timedelta(hours=24),
    '1w': timedelta(days=7),
}


def _can_access_patient(user, patient):
    if user.role == User.Role.ADMIN:
        return True
    if user.role == User.Role.PATIENT and user.pk == patient.pk:
        return True
    if user.role == User.Role.CLINICIAN:
        profile = getattr(patient, 'patient_profile', None)
        return profile and profile.clinician_id == user.pk
    return False


def _can_access_frame(user, frame):
    return _can_access_patient(user, frame.session.patient)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def frame_heatmap(request, frame_id):
    frame = get_object_or_404(PressureFrame.objects.select_related('session__patient'), pk=frame_id)
    if not _can_access_frame(request.user, frame):
        return HttpResponseForbidden()
    return Response({'plotly_json': build_heatmap_json(frame.frame_data)})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def patient_metrics_timeseries(request, patient_id):
    patient = get_object_or_404(UserModel, pk=patient_id, role=User.Role.PATIENT)
    if not _can_access_patient(request.user, patient):
        return HttpResponseForbidden()

    range_key = request.GET.get('range', '24h')
    delta = RANGE_MAP.get(range_key, RANGE_MAP['24h'])

    latest_ts = (
        Metric.objects.filter(frame__session__patient=patient)
        .order_by('-frame__timestamp')
        .values_list('frame__timestamp', flat=True)
        .first()
    )
    if not latest_ts:
        return Response({'range': range_key, 'data': []})

    since = latest_ts - delta

    metrics = (
        Metric.objects.filter(
            frame__session__patient=patient,
            frame__timestamp__gte=since,
        )
        .select_related('frame')
        .order_by('frame__timestamp')
    )

    rows = list(metrics)
    max_points = 500
    if len(rows) > max_points:
        step = len(rows) // max_points
        rows = rows[::step]

    data = [
        {
            'timestamp': m.frame.timestamp.isoformat(),
            'peak_pressure': m.peak_pressure,
            'contact_area': m.contact_area,
            'risk_score': m.risk_score,
        }
        for m in rows
    ]
    return Response({'range': range_key, 'data': data})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def session_frames(request, session_id):
    session = get_object_or_404(PressureSession.objects.select_related('patient'), pk=session_id)
    if not _can_access_patient(request.user, session.patient):
        return HttpResponseForbidden()

    frames = session.frames.all().order_by('frame_index')
    alert_indices = set(
        Alert.objects.filter(frame__session=session).values_list('frame__frame_index', flat=True)
    )
    payload = []
    for frame in frames:
        payload.append({
            'id': frame.id,
            'frame_index': frame.frame_index,
            'timestamp': frame.timestamp.isoformat(),
            'has_alert': frame.frame_index in alert_indices,
        })
    return Response({'session_id': session.id, 'frames': payload})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def frame_detail(request, frame_id):
    frame = get_object_or_404(
        PressureFrame.objects.select_related('session__patient', 'metric'),
        pk=frame_id,
    )
    if not _can_access_frame(request.user, frame):
        return HttpResponseForbidden()

    metric = getattr(frame, 'metric', None)
    return Response({
        'id': frame.id,
        'frame_index': frame.frame_index,
        'timestamp': frame.timestamp.isoformat(),
        'session_id': frame.session_id,
        'metrics': {
            'peak_pressure': metric.peak_pressure if metric else 0,
            'contact_area': metric.contact_area if metric else 0,
            'risk_score': metric.risk_score if metric else 0,
            'symmetry_score': metric.symmetry_score if metric else 0,
            'pressure_duration': metric.pressure_duration if metric else 0,
            'trend_warning': metric.trend_warning if metric else False,
        },
    })


class AlertViewSet(viewsets.ModelViewSet):
    serializer_class = AlertSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        qs = Alert.objects.select_related('patient', 'frame').order_by('-timestamp')
        if user.role == User.Role.PATIENT:
            return qs.filter(patient=user)
        if user.role == User.Role.CLINICIAN:
            return qs.filter(patient__patient_profile__clinician=user)
        return qs

    def partial_update(self, request, *args, **kwargs):
        if request.user.role not in (User.Role.CLINICIAN, User.Role.ADMIN):
            return Response({'detail': 'Only clinicians can acknowledge alerts.'}, status=403)
        return super().partial_update(request, *args, **kwargs)


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        qs = Comment.objects.select_related('patient', 'frame').prefetch_related('replies__clinician')
        if user.role == User.Role.PATIENT:
            return qs.filter(patient=user)
        if user.role == User.Role.CLINICIAN:
            return qs.filter(patient__patient_profile__clinician=user)
        return qs

    def create(self, request, *args, **kwargs):
        if request.user.role != User.Role.PATIENT:
            return Response({'detail': 'Only patients can create comments.'}, status=403)
        frame_id = request.data.get('frame_id')
        text = request.data.get('text', '').strip()
        if not frame_id or not text:
            return Response({'detail': 'frame_id and text are required.'}, status=400)
        frame = get_object_or_404(PressureFrame, pk=frame_id)
        if frame.session.patient_id != request.user.id:
            return Response({'detail': 'Cannot comment on another patient frame.'}, status=403)
        comment = Comment.objects.create(patient=request.user, frame=frame, text=text)
        serializer = self.get_serializer(comment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='replies')
    def add_reply(self, request, pk=None):
        if request.user.role != User.Role.CLINICIAN:
            return Response({'detail': 'Only clinicians can reply.'}, status=403)
        comment = self.get_object()
        text = request.data.get('text', '').strip()
        if not text:
            return Response({'detail': 'text is required.'}, status=400)
        reply = Reply.objects.create(comment=comment, clinician=request.user, text=text)
        return Response(ReplySerializer(reply).data, status=status.HTTP_201_CREATED)

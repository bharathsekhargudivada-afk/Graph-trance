import os
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Avg, Count, Max, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from accounts.decorators import admin_required, clinician_required, get_dashboard_url_for_user, patient_required
from analytics.csv_processor import parse_filename
from analytics.services import import_csv_file
from comments.models import Comment
from patients.models import PatientProfile
from sensors.models import Alert, Metric, PressureFrame, PressureSession

User = get_user_model()


class GrapheneLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    @method_decorator(never_cache)
    @method_decorator(ensure_csrf_cookie)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


class GrapheneLogoutView(LogoutView):
    next_page = reverse_lazy('accounts:login')

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


@login_required
def role_redirect(request):
    return redirect(get_dashboard_url_for_user(request.user))


@patient_required
def patient_dashboard(request):
    sessions = PressureSession.objects.filter(patient=request.user).order_by('-date')
    latest_session = sessions.first()
    latest_frame = None
    if latest_session:
        latest_frame = latest_session.frames.order_by('-frame_index').first()

    alerts = Alert.objects.filter(patient=request.user, acknowledged=False)[:10]
    summary = _plain_english_summary(request.user, latest_session)

    return render(request, 'dashboards/patient.html', {
        'sessions': sessions,
        'latest_session': latest_session,
        'latest_frame': latest_frame,
        'alerts': alerts,
        'summary': summary,
        'patient_id': request.user.id,
    })


@clinician_required
def clinician_dashboard(request):
    patient_list = User.objects.filter(
        role=User.Role.PATIENT,
        patient_profile__clinician=request.user,
    )
    selected_id = request.GET.get('patient')
    selected_patient = None
    latest_session = None
    latest_frame = None
    sessions = PressureSession.objects.none()
    if selected_id:
        selected_patient = get_object_or_404(patient_list, pk=selected_id)
    elif patient_list.exists():
        selected_patient = patient_list.first()

    if selected_patient:
        sessions = PressureSession.objects.filter(patient=selected_patient).order_by('-date')
        latest_session = sessions.first()
        if latest_session:
            latest_frame = latest_session.frames.order_by('-frame_index').first()

    comments = Comment.objects.filter(
        patient__in=patient_list,
    ).select_related('patient', 'frame').prefetch_related('replies')[:20]

    return render(request, 'dashboards/clinician.html', {
        'patients': patient_list,
        'selected_patient': selected_patient,
        'sessions': sessions if selected_patient else [],
        'latest_session': latest_session,
        'latest_frame': latest_frame,
        'comments': comments,
    })


def _build_monitoring_context():
    """Aggregate dataset monitoring stats for the admin dashboard."""
    db_path = settings.DATABASES['default']['NAME']
    db_size_mb = round(os.path.getsize(db_path) / (1024 * 1024), 1) if os.path.exists(db_path) else 0

    imported_filenames = set(PressureSession.objects.values_list('filename', flat=True))
    expected_files = sorted(settings.GTLB_DATA_DIR.glob('*.csv')) if settings.GTLB_DATA_DIR.exists() else []

    patients_by_sensor = {
        u.sensor_user_id: u
        for u in User.objects.filter(role=User.Role.PATIENT).only('id', 'username', 'sensor_user_id')
    }

    dates_seen = set()
    patients_seen = {}
    for csv_path in expected_files:
        try:
            parsed = parse_filename(csv_path.name)
        except ValueError:
            continue
        dates_seen.add(parsed.session_date)
        patients_seen[parsed.user_id] = parsed.user_id

    sorted_dates = sorted(dates_seen)
    coverage_matrix = [
        {
            'user_id': pid,
            'patient': patients_by_sensor.get(pid),
            'cells': [
                {
                    'date': d,
                    'imported': f'{pid}_{d.strftime("%Y%m%d")}.csv' in imported_filenames,
                    'filename': f'{pid}_{d.strftime("%Y%m%d")}.csv',
                }
                for d in sorted_dates
            ],
        }
        for pid in sorted(patients_seen.keys())
    ]

    patients = list(
        User.objects.filter(role=User.Role.PATIENT)
        .only('id', 'username', 'sensor_user_id')
        .order_by('username')
    )
    session_stats = {
        row['patient_id']: row
        for row in PressureSession.objects.values('patient_id').annotate(
            session_count=Count('id'),
            frame_count=Sum('frame_count'),
        )
    }
    alert_stats = dict(
        Alert.objects.values('patient_id').annotate(c=Count('id')).values_list('patient_id', 'c')
    )
    avg_risk_stats = dict(
        Metric.objects.values('frame__session__patient_id')
        .annotate(avg_risk=Avg('risk_score'))
        .values_list('frame__session__patient_id', 'avg_risk')
    )
    patient_stats = [
        {
            'username': patient.username,
            'sensor_user_id': patient.sensor_user_id,
            'session_count': session_stats.get(patient.id, {}).get('session_count', 0),
            'frame_count': session_stats.get(patient.id, {}).get('frame_count') or 0,
            'alert_count': alert_stats.get(patient.id, 0),
            'avg_risk': avg_risk_stats.get(patient.id),
        }
        for patient in patients
    ]

    sessions_by_date = list(
        PressureSession.objects.values('date')
        .annotate(sessions=Count('id'), frames=Sum('frame_count'))
        .order_by('date')
    )

    session_totals = PressureSession.objects.aggregate(
        session_count=Count('id'),
        frame_count=Sum('frame_count'),
    )
    role_counts = dict(
        User.objects.values('role').annotate(c=Count('id')).values_list('role', 'c')
    )

    return {
        'stats': {
            'user_count': sum(role_counts.values()),
            'patient_count': role_counts.get(User.Role.PATIENT, 0),
            'clinician_count': role_counts.get(User.Role.CLINICIAN, 0),
            'session_count': session_totals['session_count'] or 0,
            'frame_count': session_totals['frame_count'] or 0,
            'alert_count': Alert.objects.count(),
            'metric_count': Metric.objects.count(),
            'db_size_mb': db_size_mb,
            'expected_files': len(expected_files),
            'imported_files': len(imported_filenames),
            'coverage_pct': round(len(imported_filenames) / len(expected_files) * 100, 1) if expected_files else 0,
            'unacked_alerts': Alert.objects.filter(acknowledged=False).count(),
            'pending_comments': Comment.objects.count(),
        },
        'coverage_matrix': coverage_matrix,
        'coverage_dates': sorted_dates,
        'patient_stats': patient_stats,
        'sessions_by_date': sessions_by_date,
        'recent_sessions': PressureSession.objects.select_related('patient').order_by('-uploaded_at')[:50],
        'users': User.objects.only('username', 'role', 'sensor_user_id', 'email').order_by('role', 'username'),
    }


@admin_required
def admin_dashboard(request):
    context = _build_monitoring_context()
    return render(request, 'dashboards/admin.html', context)


@admin_required
@require_http_methods(['GET', 'POST'])
def admin_upload(request):
    if request.method == 'POST':
        files = request.FILES.getlist('csv_files')
        if not files:
            messages.error(request, 'Please select at least one CSV file.')
            return redirect('accounts:admin_upload')

        import_mode = request.POST.get('import_mode', 'skip')
        skip_existing = import_mode == 'skip'
        replace_existing = import_mode == 'replace'

        upload_dir = Path(settings.MEDIA_ROOT) / 'uploads'
        upload_dir.mkdir(parents=True, exist_ok=True)

        imported = 0
        skipped = 0
        replaced = 0
        errors = []
        for uploaded in files:
            dest = upload_dir / uploaded.name
            with dest.open('wb') as out:
                for chunk in uploaded.chunks():
                    out.write(chunk)
            existed_before = PressureSession.objects.filter(filename=uploaded.name).exists()
            try:
                import_csv_file(
                    dest,
                    skip_existing=skip_existing,
                    replace_existing=replace_existing,
                )
                if existed_before and skip_existing and not replace_existing:
                    skipped += 1
                elif existed_before and replace_existing:
                    replaced += 1
                else:
                    imported += 1
            except Exception as exc:
                errors.append(f'{uploaded.name}: {exc}')

        if imported:
            messages.success(request, f'Imported {imported} new file(s).')
        if replaced:
            messages.success(request, f'Replaced {replaced} existing file(s).')
        if skipped:
            messages.info(request, f'Skipped {skipped} file(s) already in the database.')
        for error in errors:
            messages.error(request, error)
        return redirect('accounts:admin_dashboard')

    monitoring = _build_monitoring_context()
    return render(request, 'dashboards/admin_upload.html', {
        'stats': monitoring['stats'],
        'coverage_pct': monitoring['stats']['coverage_pct'],
    })


@admin_required
@require_http_methods(['GET', 'POST'])
def admin_create_user(request):
    clinicians = User.objects.filter(role=User.Role.CLINICIAN)
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        role = request.POST.get('role', User.Role.PATIENT)
        password = request.POST.get('password', 'graphene123')
        sensor_user_id = request.POST.get('sensor_user_id', '').strip()
        clinician_id = request.POST.get('clinician')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('accounts:admin_create_user')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            sensor_user_id=sensor_user_id,
        )
        if role == User.Role.PATIENT:
            clinician = User.objects.filter(pk=clinician_id, role=User.Role.CLINICIAN).first()
            PatientProfile.objects.create(user=user, clinician=clinician)
        elif role == User.Role.CLINICIAN:
            from accounts.models import ClinicianProfile
            ClinicianProfile.objects.get_or_create(user=user)

        messages.success(request, f'User {username} created.')
        return redirect('accounts:admin_dashboard')

    return render(request, 'dashboards/admin_create_user.html', {'clinicians': clinicians})


def _plain_english_summary(user, session):
    if not session:
        return 'No pressure data has been recorded yet. Your clinician will upload session data soon.'

    metrics = Metric.objects.filter(frame__session=session).order_by('-peak_pressure')
    if not metrics.exists():
        return 'Session data is available but metrics are still being processed.'

    top = metrics.first()
    peak = top.peak_pressure
    if peak > 600:
        level = 'high'
        advice = 'Consider shifting your position and notifying your clinician.'
    elif peak > 300:
        level = 'moderate'
        advice = 'Monitor how you feel and adjust if uncomfortable.'
    else:
        level = 'low'
        advice = 'Pressure levels look comfortable for now.'

    return (
        f'Your peak pressure today was {peak:.0f}, which is {level} for this session. '
        f'Contact area covered {top.contact_area:.1f}% of the sensor mat. {advice}'
    )

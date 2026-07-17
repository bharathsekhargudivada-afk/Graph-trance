from collections import deque
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from analytics.csv_processor import parse_csv_file, parse_filename
from analytics.metrics import calculate_all_metrics
from sensors.models import Alert, Metric, PressureFrame, PressureSession, encode_frame

User = get_user_model()
BATCH_SIZE = 500


def _get_patient_for_sensor_id(sensor_user_id: str):
    return User.objects.filter(role=User.Role.PATIENT, sensor_user_id=sensor_user_id).first()


def _session_start_from_date(session_date, tz):
    naive = datetime.combine(session_date, datetime.min.time().replace(hour=8))
    if timezone.is_naive(naive):
        return timezone.make_aware(naive, tz)
    return naive


def _process_batch(frames, patient, threshold, state):
    """Create metrics and alerts for frames that already have PKs."""
    metrics = []
    alerts = []

    for frame in frames:
        metrics_data = calculate_all_metrics(frame.frame_data)
        peak = metrics_data['peak_pressure']

        if peak > threshold:
            state['consecutive_high'] += 1
        else:
            state['consecutive_high'] = 0

        predicted_peak = None
        trend_warning = False
        history = state['peak_history']
        if len(history) >= 3:
            predicted_peak = round(sum(history) / len(history), 2)
            if predicted_peak > threshold:
                trend_warning = True
        history.append(peak)

        metrics.append(Metric(
            frame=frame,
            peak_pressure=peak,
            contact_area=metrics_data['contact_area'],
            risk_score=metrics_data['risk_score'],
            symmetry_score=metrics_data['symmetry_score'],
            pressure_duration=state['consecutive_high'],
            predicted_peak=predicted_peak,
            trend_warning=trend_warning,
        ))

        if peak > threshold:
            if peak > threshold * 1.5:
                severity = Alert.Severity.CRITICAL
            elif peak > threshold * 1.2:
                severity = Alert.Severity.HIGH
            else:
                severity = Alert.Severity.MEDIUM
            alerts.append(Alert(
                frame=frame,
                patient=patient,
                severity=severity,
                message='High Pressure Detected — Please adjust position',
                timestamp=frame.timestamp,
            ))

    Metric.objects.bulk_create(metrics)
    if alerts:
        Alert.objects.bulk_create(alerts)


def import_csv_file(
    file_path: str | Path,
    *,
    skip_existing: bool = True,
    replace_existing: bool = False,
) -> PressureSession:
    path = Path(file_path)
    parsed = parse_filename(path.name)
    patient = _get_patient_for_sensor_id(parsed.user_id)
    if patient is None:
        raise ValueError(f'No patient found for sensor ID {parsed.user_id}')

    existing = PressureSession.objects.filter(
        patient=patient, date=parsed.session_date, filename=path.name
    )
    if existing.exists():
        if replace_existing:
            existing.delete()
        elif skip_existing:
            return existing.first()
        else:
            raise ValueError(
                f'Session already exists for {path.name}. '
                'Choose "Skip existing" or "Replace existing" when uploading.'
            )

    tz = timezone.get_current_timezone()
    session_start = _session_start_from_date(parsed.session_date, tz)
    interval = timedelta(seconds=settings.FRAME_INTERVAL_SECONDS)
    threshold = (
        settings.DEMO_ALERT_THRESHOLD
        if settings.USE_DEMO_ALERT_THRESHOLD
        else settings.ALERT_PRESSURE_THRESHOLD
    )
    state = {
        'consecutive_high': 0,
        'peak_history': deque(maxlen=10),
    }

    with transaction.atomic():
        session = PressureSession.objects.create(
            patient=patient,
            date=parsed.session_date,
            filename=path.name,
            session_start=session_start,
        )

        frame_batch: list[PressureFrame] = []
        frame_index = 0
        total_frames = 0

        for frame_array in parse_csv_file(path):
            timestamp = session_start + interval * frame_index
            frame_batch.append(PressureFrame(
                session=session,
                frame_index=frame_index,
                timestamp=timestamp,
                frame_data=encode_frame(frame_array),
            ))
            frame_index += 1
            total_frames += 1

            if len(frame_batch) >= BATCH_SIZE:
                PressureFrame.objects.bulk_create(frame_batch)
                _process_batch(frame_batch, patient, threshold, state)
                frame_batch.clear()

        if frame_batch:
            PressureFrame.objects.bulk_create(frame_batch)
            _process_batch(frame_batch, patient, threshold, state)

        session.frame_count = total_frames
        session.save(update_fields=['frame_count'])

    return session


def import_directory(directory: Path | None = None, *, skip_existing: bool = True) -> list[PressureSession]:
    data_dir = directory or settings.GTLB_DATA_DIR
    sessions = []
    for csv_path in sorted(data_dir.glob('*.csv')):
        sessions.append(import_csv_file(csv_path, skip_existing=skip_existing))
    return sessions

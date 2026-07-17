from django.conf import settings

from sensors.models import Alert


def get_alert_threshold() -> float:
    if settings.USE_DEMO_ALERT_THRESHOLD:
        return settings.DEMO_ALERT_THRESHOLD
    return settings.ALERT_PRESSURE_THRESHOLD


def create_alert_if_needed(frame, patient, peak_pressure: float) -> Alert | None:
    threshold = get_alert_threshold()
    if peak_pressure <= threshold:
        return None

    if peak_pressure > threshold * 1.5:
        severity = Alert.Severity.CRITICAL
    elif peak_pressure > threshold * 1.2:
        severity = Alert.Severity.HIGH
    elif peak_pressure > threshold:
        severity = Alert.Severity.MEDIUM
    else:
        severity = Alert.Severity.LOW

    return Alert.objects.create(
        frame=frame,
        patient=patient,
        severity=severity,
        message='High Pressure Detected — Please adjust position',
        timestamp=frame.timestamp,
    )

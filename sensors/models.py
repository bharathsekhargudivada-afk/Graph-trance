import numpy as np

from django.conf import settings
from django.db import models


def encode_frame(frame_array: np.ndarray) -> bytes:
    return np.asarray(frame_array, dtype=np.int16).reshape(32, 32).tobytes()


def decode_frame(frame_data: bytes) -> np.ndarray:
    return np.frombuffer(frame_data, dtype=np.int16).reshape(32, 32).copy()


class PressureSession(models.Model):
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='pressure_sessions',
        limit_choices_to={'role': 'PATIENT'},
    )
    date = models.DateField()
    filename = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    frame_count = models.PositiveIntegerField(default=0)
    session_start = models.DateTimeField()

    class Meta:
        ordering = ['-date', '-uploaded_at']
        unique_together = [['patient', 'date', 'filename']]

    def __str__(self):
        return f'{self.patient.username} — {self.date}'


class PressureFrame(models.Model):
    session = models.ForeignKey(PressureSession, on_delete=models.CASCADE, related_name='frames')
    frame_index = models.PositiveIntegerField()
    timestamp = models.DateTimeField(db_index=True)
    frame_data = models.BinaryField()

    class Meta:
        ordering = ['frame_index']
        unique_together = [['session', 'frame_index']]
        indexes = [
            models.Index(fields=['session', 'frame_index']),
        ]

    def get_array(self) -> np.ndarray:
        return decode_frame(self.frame_data)

    def __str__(self):
        return f'Frame {self.frame_index} — {self.session}'


class Metric(models.Model):
    frame = models.OneToOneField(PressureFrame, on_delete=models.CASCADE, related_name='metric')
    peak_pressure = models.FloatField(default=0)
    contact_area = models.FloatField(default=0)
    risk_score = models.FloatField(default=0)
    pressure_duration = models.PositiveIntegerField(default=0)
    symmetry_score = models.FloatField(default=0)
    predicted_peak = models.FloatField(null=True, blank=True)
    trend_warning = models.BooleanField(default=False)

    def __str__(self):
        return f'Metric for frame {self.frame_id}'


class Alert(models.Model):
    class Severity(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        CRITICAL = 'CRITICAL', 'Critical'

    frame = models.ForeignKey(PressureFrame, on_delete=models.CASCADE, related_name='alerts')
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='alerts',
        limit_choices_to={'role': 'PATIENT'},
    )
    severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.MEDIUM)
    message = models.TextField()
    timestamp = models.DateTimeField(db_index=True)
    acknowledged = models.BooleanField(default=False)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.severity}: {self.message[:50]}'

import numpy as np
from django.conf import settings
from scipy import ndimage

from sensors.models import decode_frame


def frame_to_array(frame_data) -> np.ndarray:
    if isinstance(frame_data, (bytes, memoryview)):
        return decode_frame(bytes(frame_data))
    return np.array(frame_data, dtype=np.int32)


def calculate_peak_pressure(frame: np.ndarray) -> float:
    threshold = settings.ACTIVE_PIXEL_THRESHOLD
    min_cluster = settings.MIN_CLUSTER_SIZE

    active = frame > threshold
    if not active.any():
        return 0.0

    labeled, num_features = ndimage.label(active)
    if num_features == 0:
        return 0.0

    valid_mask = np.zeros_like(active, dtype=bool)
    for label_id in range(1, num_features + 1):
        component = labeled == label_id
        if component.sum() >= min_cluster:
            valid_mask |= component

    if not valid_mask.any():
        return 0.0

    return float(frame[valid_mask].max())


def calculate_contact_area(frame: np.ndarray) -> float:
    threshold = settings.ACTIVE_PIXEL_THRESHOLD
    active_pixels = int((frame > threshold).sum())
    return (active_pixels / 1024) * 100


def calculate_risk_score(peak_pressure: float, contact_area: float) -> float:
    saturation = settings.PRESSURE_SATURATION
    score = (peak_pressure / saturation) * 10 + (contact_area / 100) * 2
    return round(min(10.0, score), 2)


def calculate_symmetry_score(frame: np.ndarray) -> float:
    threshold = settings.ACTIVE_PIXEL_THRESHOLD
    left_sum = float(frame[:, :16][frame[:, :16] > threshold].sum())
    right_sum = float(frame[:, 16:][frame[:, 16:] > threshold].sum())
    total = left_sum + right_sum
    if total == 0:
        return 1.0
    return round(1.0 - abs(left_sum - right_sum) / total, 3)


def calculate_all_metrics(frame_data) -> dict:
    frame = frame_to_array(frame_data)
    peak = calculate_peak_pressure(frame)
    contact = calculate_contact_area(frame)
    return {
        'peak_pressure': peak,
        'contact_area': round(contact, 2),
        'risk_score': calculate_risk_score(peak, contact),
        'symmetry_score': calculate_symmetry_score(frame),
    }

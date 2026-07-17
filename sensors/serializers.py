from rest_framework import serializers

from sensors.models import Alert, PressureFrame


class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = ['id', 'frame', 'patient', 'severity', 'message', 'timestamp', 'acknowledged']


class FrameListSerializer(serializers.ModelSerializer):
    class Meta:
        model = PressureFrame
        fields = ['id', 'frame_index', 'timestamp']


class MetricTimeseriesSerializer(serializers.Serializer):
    timestamp = serializers.DateTimeField()
    peak_pressure = serializers.FloatField()
    contact_area = serializers.FloatField()
    risk_score = serializers.FloatField()

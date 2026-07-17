from django.contrib import admin

from .models import Alert, Metric, PressureFrame, PressureSession


class PressureFrameInline(admin.TabularInline):
    model = PressureFrame
    extra = 0
    fields = ('frame_index', 'timestamp')
    readonly_fields = ('frame_index', 'timestamp')
    can_delete = False
    max_num = 0


@admin.register(PressureSession)
class PressureSessionAdmin(admin.ModelAdmin):
    list_display = ('patient', 'date', 'filename', 'frame_count', 'uploaded_at')
    list_filter = ('date', 'patient')
    search_fields = ('filename', 'patient__username')
    inlines = [PressureFrameInline]


@admin.register(PressureFrame)
class PressureFrameAdmin(admin.ModelAdmin):
    list_display = ('session', 'frame_index', 'timestamp')
    list_filter = ('session__date',)


@admin.register(Metric)
class MetricAdmin(admin.ModelAdmin):
    list_display = ('frame', 'peak_pressure', 'contact_area', 'risk_score', 'trend_warning')
    list_filter = ('trend_warning',)


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('patient', 'severity', 'timestamp', 'acknowledged', 'message')
    list_filter = ('severity', 'acknowledged')

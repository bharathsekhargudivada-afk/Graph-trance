from django.urls import path
from rest_framework.routers import DefaultRouter

from sensors import api_views

router = DefaultRouter()
router.register(r'alerts', api_views.AlertViewSet, basename='alert')
router.register(r'comments', api_views.CommentViewSet, basename='comment')

urlpatterns = [
    path('frames/<int:frame_id>/heatmap/', api_views.frame_heatmap, name='frame_heatmap'),
    path('frames/<int:frame_id>/', api_views.frame_detail, name='frame_detail'),
    path('sessions/<int:session_id>/frames/', api_views.session_frames, name='session_frames'),
    path('patients/<int:patient_id>/metrics/', api_views.patient_metrics_timeseries, name='patient_metrics'),
] + router.urls

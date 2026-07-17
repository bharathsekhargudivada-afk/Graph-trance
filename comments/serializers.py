from rest_framework import serializers

from comments.models import Comment, Reply


class ReplySerializer(serializers.ModelSerializer):
    clinician_name = serializers.CharField(source='clinician.get_full_name', read_only=True)

    class Meta:
        model = Reply
        fields = ['id', 'comment', 'clinician', 'clinician_name', 'text', 'created_at']
        read_only_fields = ['clinician', 'created_at']


class CommentSerializer(serializers.ModelSerializer):
    replies = ReplySerializer(many=True, read_only=True)
    frame_index = serializers.IntegerField(source='frame.frame_index', read_only=True)
    frame_timestamp = serializers.DateTimeField(source='frame.timestamp', read_only=True)
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)

    class Meta:
        model = Comment
        fields = [
            'id', 'patient', 'patient_name', 'frame', 'frame_index',
            'frame_timestamp', 'text', 'created_at', 'replies',
        ]
        read_only_fields = ['patient', 'created_at']

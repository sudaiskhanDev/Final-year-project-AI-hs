
from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Notification
        fields = [
            "notification_id",
            "user",
            "title",
            "message",
            "notification_type",
            "is_read",
            "related_url",
            "created_at",
        ]

        read_only_fields = [
            "notification_id",
            "user",
            "created_at",
        ]

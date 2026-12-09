
from rest_framework import serializers

from apps.accounts.models import HRProfile, User


class HRProfileSerializer(serializers.ModelSerializer):

    user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all()
    )

    class Meta:
        model = HRProfile

        fields = [
            "hr_id",
            "user",
            "department",
            "designation",
            "created_at",
        ]

        read_only_fields = [
            "hr_id",
            "created_at",
        ]

    def validate_user(self, value):

        if value.role != "hr":
            raise serializers.ValidationError(
                "Selected user is not an HR."
            )

        return value

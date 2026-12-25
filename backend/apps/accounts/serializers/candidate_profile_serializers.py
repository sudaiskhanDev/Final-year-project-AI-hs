from rest_framework import serializers

from apps.accounts.models import CandidateProfile, User


class CandidateProfileSerializer(serializers.ModelSerializer):

    user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all()
    )

    class Meta:
        model = CandidateProfile

        fields = [
            "candidate_id",
            "user",
            "date_of_birth",
            "gender",
            "address",
            "professional_headline",
            "professional_summary",
            "profile_picture",
            "created_at",
        ]

        read_only_fields = [
            "candidate_id",
            "created_at",
        ]

    def validate_user(self, value):

        if value.role != "candidate":
            raise serializers.ValidationError(
                "Selected user is not a candidate."
            )

        return value
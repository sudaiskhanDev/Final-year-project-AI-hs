from rest_framework import serializers

from apps.candidates.models import CandExperience


class CandExperienceSerializer(serializers.ModelSerializer):
    """
    CandExperience serializer for DRF.

    - candidate: read-only (view se request.user.candidate_profile assign hoga)
    - full_name / email: nested display only
    """

    full_name = serializers.CharField(
        source="candidate.user.full_name",
        read_only=True,
    )
    email = serializers.CharField(
        source="candidate.user.email",
        read_only=True,
    )

    class Meta:
        model = CandExperience

        fields = [
            "exp_id",
            "candidate",
            "full_name",
            "email",
            "company_name",
            "designation",
            "start_date",
            "end_date",
        ]

        read_only_fields = [
            "exp_id",
            "candidate",
        ]

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))

        if start and end and end < start:
            raise serializers.ValidationError({
                "end_date": "end_date cannot be earlier than start_date."
            })

        return attrs
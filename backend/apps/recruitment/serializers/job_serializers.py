from rest_framework import serializers

from apps.recruitment.models import Job


class JobSerializer(serializers.ModelSerializer):
    """
    Job serializer for DRF.

    - hr: read-only (view se request.user.hr_profile ya body se hr_id assign hoga)
    - hr_name / hr_email / department: nested display
    """

    hr_name = serializers.CharField(
        source="hr.user.full_name",
        read_only=True,
    )
    hr_email = serializers.CharField(
        source="hr.user.email",
        read_only=True,
    )
    department = serializers.CharField(
        source="hr.department",
        read_only=True,
    )

    class Meta:
        model = Job

        fields = [
            "job_id",
            "hr",
            "hr_name",
            "hr_email",
            "department",
            "job_title",
            "job_description",
            "required_exp",
            "minimum_score",
            "due_date",
            "created_at",
        ]

        read_only_fields = [
            "job_id",
            "hr",
            "created_at",
        ]

    def validate_required_exp(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "required_exp cannot be negative."
            )
        return value

    def validate_minimum_score(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError(
                "minimum_score must be between 0 and 100."
            )
        return value
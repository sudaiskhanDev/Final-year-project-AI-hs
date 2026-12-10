from rest_framework import serializers

from apps.hiring.models import AIInterview


class AIInterviewSerializer(serializers.ModelSerializer):
    """
    AIInterview serializer.

    - application: read-only (FK — view se assign hoga)
    - candidate_name / job_title: nested display
    """

    candidate_name = serializers.CharField(
        source="application.candidate.user.full_name",
        read_only=True,
    )
    job_title = serializers.CharField(
        source="application.job.job_title",
        read_only=True,
    )

    class Meta:
        model = AIInterview

        fields = [
            "interview_id",
            "application",
            "candidate_name",
            "job_title",
            "interview_mode",
            "interview_round",
            "video_path",
            "overall_score",
            "interview_status",
            "started_at",
            "completed_at",
        ]

        read_only_fields = [
            "interview_id",
            "application",
        ]

    def validate_overall_score(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError(
                "overall_score must be between 0 and 100."
            )
        return value
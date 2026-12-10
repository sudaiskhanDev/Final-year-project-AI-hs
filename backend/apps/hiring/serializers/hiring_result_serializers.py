from rest_framework import serializers

from apps.hiring.models import HiringResult


class HiringResultSerializer(serializers.ModelSerializer):
    """
    HiringResult serializer.

    - application: read-only (OneToOne — view se assign hoga)
    - candidate_name / job_title: nested display
    """

    candidate_name = serializers.CharField(
        source="application.candidate.user.full_name",
        read_only=True,
    )
    candidate_email = serializers.CharField(
        source="application.candidate.user.email",
        read_only=True,
    )
    job_title = serializers.CharField(
        source="application.job.job_title",
        read_only=True,
    )

    class Meta:
        model = HiringResult

        fields = [
            "result_id",
            "application",
            "candidate_name",
            "candidate_email",
            "job_title",
            "final_score",
            "ranking",
            "selection_status",
            "remarks",
            "decision_date",
        ]

        read_only_fields = [
            "result_id",
            "application",
        ]

    def validate_final_score(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError(
                "final_score must be between 0 and 100."
            )
        return value

    def validate_ranking(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "ranking cannot be negative."
            )
        return value
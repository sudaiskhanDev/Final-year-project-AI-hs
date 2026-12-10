from rest_framework import serializers

from apps.hiring.models import ResumeMatching


class ResumeMatchingSerializer(serializers.ModelSerializer):
    """
    ResumeMatching serializer.

    - application: read-only (OneToOne — view se assign hoga)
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
        model = ResumeMatching

        fields = [
            "matching_id",
            "application",
            "candidate_name",
            "job_title",
            "skills_score",
            "experience_score",
            "qualification_score",
            "total_score",
            "status",
            "evaluated_at",
        ]

        read_only_fields = [
            "matching_id",
            "application",
        ]

    def validate(self, attrs):
        # Scores 0-100 range mein hone chahiye
        for field in ("skills_score", "experience_score",
                      "qualification_score", "total_score"):
            value = attrs.get(field, getattr(self.instance, field, None))
            if value is not None and (value < 0 or value > 100):
                raise serializers.ValidationError({
                    field: f"{field} must be between 0 and 100."
                })
        return attrs
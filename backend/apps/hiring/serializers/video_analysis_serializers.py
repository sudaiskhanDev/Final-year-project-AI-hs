from rest_framework import serializers

from apps.hiring.models import VideoAnalysis


class VideoAnalysisSerializer(serializers.ModelSerializer):
    """
    VideoAnalysis serializer.

    - interview: read-only (OneToOne — view se assign hoga)
    - candidate_name: nested display
    """

    candidate_name = serializers.CharField(
        source="interview.application.candidate.user.full_name",
        read_only=True,
    )

    class Meta:
        model = VideoAnalysis

        fields = [
            "analysis_id",
            "interview",
            "candidate_name",
            "eye_contact_score",
            "dress_code",
            "dress_score",
            "confidence_score",
            "overall_video_score",
            "analyzed_at",
        ]

        read_only_fields = [
            "analysis_id",
            "interview",
        ]

    def validate(self, attrs):
        for field in ("eye_contact_score", "dress_score",
                      "confidence_score", "overall_video_score"):
            value = attrs.get(field, getattr(self.instance, field, None))
            if value is not None and (value < 0 or value > 100):
                raise serializers.ValidationError({
                    field: f"{field} must be between 0 and 100."
                })
        return attrs
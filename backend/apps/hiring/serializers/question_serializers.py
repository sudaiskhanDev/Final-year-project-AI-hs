from rest_framework import serializers

from apps.hiring.models import Question


class QuestionSerializer(serializers.ModelSerializer):
    """
    Question serializer.

    - interview: read-only (FK — view se assign hoga)
    - candidate_name: nested display
    """

    candidate_name = serializers.CharField(
        source="interview.application.candidate.user.full_name",
        read_only=True,
    )
    interview_round = serializers.CharField(
        source="interview.interview_round",
        read_only=True,
    )

    class Meta:
        model = Question

        fields = [
            "question_id",
            "interview",
            "candidate_name",
            "interview_round",
            "question_text",
            "answer_text",
            "answer_score",
            "time_taken",
        ]

        read_only_fields = [
            "question_id",
            "interview",
        ]

    def validate_answer_score(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError(
                "answer_score must be between 0 and 100."
            )
        return value

    def validate_time_taken(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "time_taken cannot be negative."
            )
        return value
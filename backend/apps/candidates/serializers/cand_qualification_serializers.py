from rest_framework import serializers

from apps.candidates.models import CandidateQualification
from apps.masterdata.models import Qualification


class CandidateQualificationSerializer(serializers.ModelSerializer):
    """
    Junction: Candidate <-> Qualification.
    """

    qualification = serializers.PrimaryKeyRelatedField(
        queryset=Qualification.objects.all(),
    )
    qualification_name = serializers.CharField(
        source="qualification.qualification_name",
        read_only=True,
    )
    full_name = serializers.CharField(
        source="candidate.user.full_name",
        read_only=True,
    )

    class Meta:
        model = CandidateQualification

        fields = [
            "cq_id",
            "candidate",
            "full_name",
            "qualification",
            "qualification_name",
        ]

        read_only_fields = [
            "cq_id",
            "candidate",
        ]

    def validate(self, attrs):
        request = self.context.get("request")

        qualification = attrs.get("qualification")
        candidate = self.instance.candidate if self.instance else None

        if candidate is None and request is not None:
            candidate = getattr(request.user, "candidate_profile", None)

        if candidate and qualification:
            qs = CandidateQualification.objects.filter(
                candidate=candidate,
                qualification=qualification,
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "This candidate already has this qualification."
                )

        return attrs
from rest_framework import serializers

from apps.candidates.models import Resume
from apps.recruitment.models import Application


class ApplicationSerializer(serializers.ModelSerializer):
    """
    Application serializer.

    - candidate: read-only (view se assign hoga)
    - job: job_id accept karta hai
    - resume: optional, candidate ka hona chahiye
    - candidate_name / job_title / resume_file: nested display
    """

    candidate_name = serializers.CharField(
        source="candidate.user.full_name",
        read_only=True,
    )
    candidate_email = serializers.CharField(
        source="candidate.user.email",
        read_only=True,
    )
    job_title = serializers.CharField(
        source="job.job_title",
        read_only=True,
    )
    resume_file = serializers.CharField(
        source="resume.file_name",
        read_only=True,
    )

    class Meta:
        model = Application

        fields = [
            "application_id",
            "candidate",
            "candidate_name",
            "candidate_email",
            "job",
            "job_title",
            "resume",
            "resume_file",
            "application_status",
            "applied_at",
        ]

        read_only_fields = [
            "application_id",
            "candidate",
            "applied_at",
        ]

    def validate(self, attrs):
        candidate = self.instance.candidate if self.instance else None

        # Create case: candidate view se save(candidate=...) mein aayega
        if candidate is None:
            candidate = attrs.get("candidate")

        job = attrs.get("job", getattr(self.instance, "job", None))
        resume = attrs.get("resume", getattr(self.instance, "resume", None))

        # Resume candidate ka hona chahiye
        if resume is not None and candidate is not None:
            if resume.candidate_id != candidate.candidate_id:
                raise serializers.ValidationError({
                    "resume": "Resume does not belong to this candidate."
                })

        # Duplicate application check
        if candidate and job:
            qs = Application.objects.filter(candidate=candidate, job=job)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "You have already applied for this job."
                )

        return attrs
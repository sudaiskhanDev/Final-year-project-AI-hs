from rest_framework import serializers

from apps.masterdata.models import Qualification
from apps.recruitment.models import JobQualification


class JobQualificationSerializer(serializers.ModelSerializer):
    """
    Junction: Job <-> Qualification.
    """

    qualification = serializers.PrimaryKeyRelatedField(
        queryset=Qualification.objects.all(),
    )
    qualification_name = serializers.CharField(
        source="qualification.qualification_name",
        read_only=True,
    )
    job_title = serializers.CharField(
        source="job.job_title",
        read_only=True,
    )

    class Meta:
        model = JobQualification

        fields = [
            "job_qualification_id",
            "job",
            "job_title",
            "qualification",
            "qualification_name",
        ]

        read_only_fields = [
            "job_qualification_id",
            "job",
        ]

    def validate(self, attrs):
        qualification = attrs.get("qualification")
        job = self.instance.job if self.instance else None

        if job is None:
            job = self.initial_data.get("job") if hasattr(self, "initial_data") else None

        if job and qualification:
            qs = JobQualification.objects.filter(job=job, qualification=qualification)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "This job already has this qualification."
                )

        return attrs
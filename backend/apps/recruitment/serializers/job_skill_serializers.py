from rest_framework import serializers

from apps.masterdata.models import Skill
from apps.recruitment.models import JobSkill


class JobSkillSerializer(serializers.ModelSerializer):
    """
    Junction: Job <-> Skill.
    """

    skill = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(),
    )
    skill_name = serializers.CharField(
        source="skill.skill_name",
        read_only=True,
    )
    job_title = serializers.CharField(
        source="job.job_title",
        read_only=True,
    )

    class Meta:
        model = JobSkill

        fields = [
            "job_skill_id",
            "job",
            "job_title",
            "skill",
            "skill_name",
        ]

        read_only_fields = [
            "job_skill_id",
            "job",
        ]

    def validate(self, attrs):
        skill = attrs.get("skill")
        job = self.instance.job if self.instance else None

        # Create case: job view se aayega (save(job=...))
        if job is None:
            job = self.initial_data.get("job") if hasattr(self, "initial_data") else None

        if job and skill:
            qs = JobSkill.objects.filter(job=job, skill=skill)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "This job already has this skill."
                )

        return attrs
from rest_framework import serializers

from apps.candidates.models import CandidateSkill
from apps.masterdata.models import Skill


class CandidateSkillSerializer(serializers.ModelSerializer):
    """
    Junction: Candidate <-> Skill.

    - candidate: read-only (view se assign hoga)
    - skill: skill_id accept karta hai (PKRelatedField)
    - skill_name: read-only display
    """

    skill = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(),
    )
    skill_name = serializers.CharField(
        source="skill.skill_name",
        read_only=True,
    )
    full_name = serializers.CharField(
        source="candidate.user.full_name",
        read_only=True,
    )

    class Meta:
        model = CandidateSkill

        fields = [
            "candidate_skill_id",
            "candidate",
            "full_name",
            "skill",
            "skill_name",
        ]

        read_only_fields = [
            "candidate_skill_id",
            "candidate",
        ]

    def validate(self, attrs):
        request = self.context.get("request")

        skill = attrs.get("skill")
        candidate = self.instance.candidate if self.instance else None

        # Create case: candidate view se aayega
        if candidate is None and request is not None:
            candidate = getattr(request.user, "candidate_profile", None)

        if candidate and skill:
            qs = CandidateSkill.objects.filter(candidate=candidate, skill=skill)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "This candidate already has this skill."
                )

        return attrs
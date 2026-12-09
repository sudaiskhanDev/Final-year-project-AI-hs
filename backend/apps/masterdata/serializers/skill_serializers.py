from rest_framework import serializers
from apps.masterdata.models import Skill


class SkillSerializer(serializers.ModelSerializer):

    class Meta:
        model = Skill
        fields = [
            "skill_id",
            "skill_name",
            "created_at",
        ]

        read_only_fields = [
            "skill_id",
            "created_at",
        ]

    def validate_skill_name(self, value):
        name = value.strip()

        if not name:
            raise serializers.ValidationError(
                "Skill name cannot be empty."
            )

        queryset = Skill.objects.filter(
            skill_name__iexact=name
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError(
                "Skill already exists."
            )

        return name
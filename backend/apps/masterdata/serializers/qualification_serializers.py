from rest_framework import serializers
from apps.masterdata.models import Qualification


class QualificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Qualification
        fields = [
            "qualification_id",
            "qualification_name",
            "created_at",
        ]

        read_only_fields = [
            "qualification_id",
            "created_at",
        ]

    def validate_qualification_name(self, value):
        name = value.strip()

        if not name:
            raise serializers.ValidationError(
                "Qualification name cannot be empty."
            )

        queryset = Qualification.objects.filter(
            qualification_name__iexact=name
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError(
                "Qualification already exists."
            )

        return name
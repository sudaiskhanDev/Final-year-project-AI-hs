from rest_framework import serializers
from apps.masterdata.models import Language


class LanguageSerializer(serializers.ModelSerializer):

    class Meta:
        model = Language
        fields = [
            "lang_id",
            "language_name",
            "created_at",
        ]

        read_only_fields = [
            "lang_id",
            "created_at",
        ]

    def validate_language_name(self, value):
        name = value.strip()

        if not name:
            raise serializers.ValidationError(
                "Language name cannot be empty."
            )

        queryset = Language.objects.filter(
            language_name__iexact=name
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError(
                "Language already exists."
            )

        return name
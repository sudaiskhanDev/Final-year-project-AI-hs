from rest_framework import serializers

from apps.candidates.models import CandLanguage
from apps.masterdata.models import Language


class CandLanguageSerializer(serializers.ModelSerializer):
    """
    Junction: Candidate <-> Language (with proficiency level).
    """

    language = serializers.PrimaryKeyRelatedField(
        queryset=Language.objects.all(),
    )
    language_name = serializers.CharField(
        source="language.language_name",
        read_only=True,
    )
    full_name = serializers.CharField(
        source="candidate.user.full_name",
        read_only=True,
    )

    class Meta:
        model = CandLanguage

        fields = [
            "cand_lang_id",
            "candidate",
            "full_name",
            "language",
            "language_name",
            "proficiency_lvl",
        ]

        read_only_fields = [
            "cand_lang_id",
            "candidate",
        ]

    def validate(self, attrs):
        request = self.context.get("request")

        language = attrs.get("language")
        candidate = self.instance.candidate if self.instance else None

        if candidate is None and request is not None:
            candidate = getattr(request.user, "candidate_profile", None)

        if candidate and language:
            qs = CandLanguage.objects.filter(
                candidate=candidate,
                language=language,
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "This candidate already has this language."
                )

        return attrs
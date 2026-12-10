import os

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

from rest_framework import serializers

from apps.candidates.models import Resume

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE_MB = 5


class ResumeSerializer(serializers.ModelSerializer):
    """
    Resume serializer with file upload support.

    - file: write_only FileField (POST/PUT/PATCH)
    - candidate: read-only (view se assign hoga)
    - file_name / file_path: read-only (serializer create ke waqt set karta hai)
    """

    file = serializers.FileField(
        write_only=True,
        required=False,   # update pe file optional
    )
    full_name = serializers.CharField(
        source="candidate.user.full_name",
        read_only=True,
    )
    email = serializers.CharField(
        source="candidate.user.email",
        read_only=True,
    )

    class Meta:
        model = Resume

        fields = [
            "resume_id",
            "candidate",
            "full_name",
            "email",
            "file",
            "file_name",
            "file_path",
            "uploaded_at",
        ]

        read_only_fields = [
            "resume_id",
            "candidate",
            "file_name",
            "file_path",
            "uploaded_at",
        ]

    # ---------- validation ----------

    def validate_file(self, value):
        ext = os.path.splitext(value.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise serializers.ValidationError(
                f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}"
            )

        if value.size > MAX_FILE_SIZE_MB * 1024 * 1024:
            raise serializers.ValidationError(
                f"File too large. Max {MAX_FILE_SIZE_MB} MB allowed."
            )

        return value

    # ---------- create ----------

    def create(self, validated_data):
        uploaded_file = validated_data.pop("file", None)
        if uploaded_file is None:
            raise serializers.ValidationError({"file": "file is required."})

        candidate = validated_data.get("candidate")
        # Fallback: agar view ne candidate assign nahi kiya to request.user se lo
        if candidate is None:
            request = self.context.get("request")
            candidate = getattr(request.user, "candidate_profile", None)
            validated_data["candidate"] = candidate

        if candidate is None:
            raise serializers.ValidationError(
                {"candidate": "Candidate profile not found for current user."}
            )

        # Save file to media/resumes/
        save_path = os.path.join("resumes", uploaded_file.name)
        saved_path = default_storage.save(
            save_path,
            ContentFile(uploaded_file.read()),
        )
        file_url = settings.MEDIA_URL + saved_path

        validated_data["file_name"] = uploaded_file.name
        validated_data["file_path"] = file_url

        return Resume.objects.create(**validated_data)

    # ---------- update ----------

    def update(self, instance, validated_data):
        uploaded_file = validated_data.pop("file", None)

        if uploaded_file is not None:
            ext = os.path.splitext(uploaded_file.name)[1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                raise serializers.ValidationError(
                    {"file": f"Unsupported file type '{ext}'."}
                )
            if uploaded_file.size > MAX_FILE_SIZE_MB * 1024 * 1024:
                raise serializers.ValidationError(
                    {"file": f"File too large. Max {MAX_FILE_SIZE_MB} MB."}
                )

            save_path = os.path.join("resumes", uploaded_file.name)
            saved_path = default_storage.save(
                save_path,
                ContentFile(uploaded_file.read()),
            )
            instance.file_name = uploaded_file.name
            instance.file_path = settings.MEDIA_URL + saved_path

        # Allow renaming
        if "file_name" in validated_data:
            instance.file_name = validated_data["file_name"]

        instance.save()
        return instance
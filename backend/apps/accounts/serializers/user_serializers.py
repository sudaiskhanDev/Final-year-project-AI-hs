
from rest_framework import serializers

from apps.accounts.models import User


class UserSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        required=False,
        min_length=8
    )

    class Meta:
        model = User

        fields = [
            "user_id",
            "full_name",
            "email",
            "phone_no",
            "role",
            "password",
            "created_at",
        ]

        read_only_fields = [
            "user_id",
            "created_at",
        ]

    def validate_email(self, value):

        email = value.lower()

        queryset = User.objects.filter(
            email__iexact=email
        )

        if self.instance:
            queryset = queryset.exclude(
                user_id=self.instance.user_id
            )

        if queryset.exists():
            raise serializers.ValidationError(
                "Email already registered."
            )

        return email

    def update(self, instance, validated_data):

        password = validated_data.pop(
            "password",
            None
        )

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if password:
            instance.set_password(password)

        instance.save()

        return instance


from rest_framework import serializers

from apps.recruitment.models import Job
from apps.masterdata.models import JobCategory, JobSubCategory


class JobSerializer(serializers.ModelSerializer):

    hr_name = serializers.CharField(
        source="hr.user.full_name",
        read_only=True,
    )

    hr_email = serializers.CharField(
        source="hr.user.email",
        read_only=True,
    )

    department = serializers.CharField(
        source="hr.department",
        read_only=True,
    )

    category_name = serializers.CharField(
        source="category.category_name",
        read_only=True,
    )

    subcategory_name = serializers.CharField(
        source="subcategory.subcategory_name",
        read_only=True,
    )

    class Meta:
        model = Job

        fields = [
            "job_id",
            "hr",
            "hr_name",
            "hr_email",
            "department",

            "category",
            "category_name",

            "subcategory",
            "subcategory_name",

            "job_title",
            "job_description",
            "required_exp",
            "minimum_score",
            "due_date",
            "created_at",
        ]

        read_only_fields = [
            "job_id",
            "hr",
            "created_at",
        ]

    def validate_required_exp(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "required_exp cannot be negative."
            )
        return value

    def validate_minimum_score(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError(
                "minimum_score must be between 0 and 100."
            )
        return value

    def validate(self, attrs):

        category = attrs.get(
            "category",
            getattr(self.instance, "category", None)
        )

        subcategory = attrs.get(
            "subcategory",
            getattr(self.instance, "subcategory", None)
        )

        if category is None:
            raise serializers.ValidationError({
                "category": "Category is required."
            })

        if subcategory is None:
            raise serializers.ValidationError({
                "subcategory": "Subcategory is required."
            })

        if subcategory.category_id != category.category_id:
            raise serializers.ValidationError({
                "subcategory": (
                    "Selected subcategory does not belong "
                    "to the selected category."
                )
            })

        return attrs

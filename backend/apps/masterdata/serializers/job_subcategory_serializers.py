
from rest_framework import serializers
from apps.masterdata.models import JobSubCategory


class JobSubCategorySerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(
        source="category.category_name",
        read_only=True
    )

    class Meta:
        model = JobSubCategory
        fields = [
            "subcategory_id",
            "category",
            "category_name",
            "subcategory_name",
            "created_at"
        ]
        read_only_fields = [
            "subcategory_id",
            "created_at"
        ]

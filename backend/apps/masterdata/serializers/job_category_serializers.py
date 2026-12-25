
from rest_framework import serializers
from apps.masterdata.models import JobCategory


class JobCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = JobCategory
        fields = [
            "category_id",
            "category_name",
            "created_at"
        ]
        read_only_fields = ["category_id", "created_at"]

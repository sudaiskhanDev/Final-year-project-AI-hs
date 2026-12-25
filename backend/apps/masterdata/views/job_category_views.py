
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.masterdata.models import JobCategory
from apps.masterdata.serializers.job_category_serializers import JobCategorySerializer


@api_view(["POST"])
def job_category_create(request):
    serializer = JobCategorySerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()
        return Response({
            "success": True,
            "message": "Job category created successfully",
            "data": serializer.data
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
def job_category_list(request):
    categories = JobCategory.objects.all()
    serializer = JobCategorySerializer(categories, many=True)

    return Response({
        "success": True,
        "data": serializer.data
    }, status=status.HTTP_200_OK)


@api_view(["GET"])
def job_category_detail(request, category_id):
    category = get_object_or_404(JobCategory, pk=category_id)
    serializer = JobCategorySerializer(category)

    return Response({
        "success": True,
        "data": serializer.data
    }, status=status.HTTP_200_OK)


@api_view(["PUT", "PATCH"])
def job_category_update(request, category_id):
    category = get_object_or_404(JobCategory, pk=category_id)

    serializer = JobCategorySerializer(
        category,
        data=request.data,
        partial=True
    )

    if serializer.is_valid():
        serializer.save()
        return Response({
            "success": True,
            "message": "Job category updated successfully",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(["DELETE"])
def job_category_delete(request, category_id):
    category = get_object_or_404(JobCategory, pk=category_id)
    category.delete()

    return Response({
        "success": True,
        "message": "Job category deleted successfully"
    }, status=status.HTTP_200_OK)

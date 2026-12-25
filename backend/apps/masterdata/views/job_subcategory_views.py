
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.masterdata.models import JobSubCategory
from apps.masterdata.serializers.job_subcategory_serializers import JobSubCategorySerializer


@api_view(["POST"])
def job_subcategory_create(request):
    serializer = JobSubCategorySerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()
        return Response({
            "success": True,
            "message": "Job subcategory created successfully",
            "data": serializer.data
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
def job_subcategory_list(request):
    subcategories = JobSubCategory.objects.select_related("category").all()
    serializer = JobSubCategorySerializer(subcategories, many=True)

    return Response({
        "success": True,
        "data": serializer.data
    }, status=status.HTTP_200_OK)


@api_view(["GET"])
def job_subcategory_detail(request, subcategory_id):
    subcategory = get_object_or_404(
        JobSubCategory.objects.select_related("category"),
        pk=subcategory_id
    )

    serializer = JobSubCategorySerializer(subcategory)

    return Response({
        "success": True,
        "data": serializer.data
    }, status=status.HTTP_200_OK)


@api_view(["PUT", "PATCH"])
def job_subcategory_update(request, subcategory_id):
    subcategory = get_object_or_404(JobSubCategory, pk=subcategory_id)

    serializer = JobSubCategorySerializer(
        subcategory,
        data=request.data,
        partial=True
    )

    if serializer.is_valid():
        serializer.save()
        return Response({
            "success": True,
            "message": "Job subcategory updated successfully",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(["DELETE"])
def job_subcategory_delete(request, subcategory_id):
    subcategory = get_object_or_404(JobSubCategory, pk=subcategory_id)
    subcategory.delete()

    return Response({
        "success": True,
        "message": "Job subcategory deleted successfully"
    }, status=status.HTTP_200_OK)

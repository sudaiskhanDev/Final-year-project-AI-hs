from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.recruitment.models import Application
from apps.hiring.models import HiringResult
from apps.hiring.serializers.hiring_result_serializers import (
    HiringResultSerializer,
)


# ============================================================
# CREATE HIRING RESULT
# POST /api/hiring-results/create/
# ============================================================
@api_view(["POST"])
def hiring_result_create(request):

    application_id = request.data.get("application_id")

    if not application_id:
        return Response({
            "success": False,
            "message": "application_id is required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        application = Application.objects.get(pk=application_id)
    except (Application.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Application not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # OneToOne duplicate check
    if HiringResult.objects.filter(application=application).exists():
        return Response({
            "success": False,
            "message": "Hiring result already exists for this application",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)

    serializer = HiringResultSerializer(data=request.data)

    if serializer.is_valid():
        hr = serializer.save(application=application)

        return Response({
            "success": True,
            "message": "Hiring result created",
            "data": HiringResultSerializer(hr).data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# LIST HIRING RESULTS
# GET /api/hiring-results/
# ============================================================
@api_view(["GET"])
def hiring_result_list(request):

    items = HiringResult.objects.select_related(
        "application",
        "application__candidate",
        "application__candidate__user",
        "application__job",
    ).all()

    serializer = HiringResultSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Hiring results fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# ============================================================
# GET ONE HIRING RESULT
# GET /api/hiring-results/<result_id>/
# ============================================================
@api_view(["GET"])
def hiring_result_detail(request, result_id):

    hr = get_object_or_404(
        HiringResult.objects.select_related(
            "application__candidate__user",
            "application__job",
        ),
        pk=result_id,
    )

    return Response({
        "success": True,
        "message": "Hiring result fetched",
        "data": HiringResultSerializer(hr).data,
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE HIRING RESULT
# PUT / PATCH /api/hiring-results/<result_id>/update/
# ============================================================
@api_view(["PUT", "PATCH"])
def hiring_result_update(request, result_id):

    hr = get_object_or_404(HiringResult, pk=result_id)

    serializer = HiringResultSerializer(
        hr,
        data=request.data,
        partial=True,
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Hiring result updated",
            "data": {"result_id": hr.result_id},
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# DELETE HIRING RESULT
# DELETE /api/hiring-results/<result_id>/delete/
# ============================================================
@api_view(["DELETE"])
def hiring_result_delete(request, result_id):

    hr = get_object_or_404(HiringResult, pk=result_id)

    hr.delete()

    return Response({
        "success": True,
        "message": "Hiring result deleted",
        "data": None,
    }, status=status.HTTP_200_OK)
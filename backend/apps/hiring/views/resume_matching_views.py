from django.utils import timezone
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.recruitment.models import Application
from apps.hiring.models import ResumeMatching
from apps.hiring.serializers.resume_matching_serializers import (
    ResumeMatchingSerializer,
)


# ============================================================
# CREATE RESUME MATCHING
# POST /api/resume-matchings/create/
# ============================================================
@api_view(["POST"])
def resume_matching_create(request):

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
    if ResumeMatching.objects.filter(application=application).exists():
        return Response({
            "success": False,
            "message": "Resume matching already exists for this application",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)

    serializer = ResumeMatchingSerializer(data=request.data)

    if serializer.is_valid():
        # Auto-set evaluated_at if completed
        validated = serializer.validated_data
        status_val = validated.get("status", "pending")
        evaluated_at = validated.get("evaluated_at")

        if status_val == "completed" and not evaluated_at:
            evaluated_at = timezone.now()

        rm = serializer.save(
            application=application,
            evaluated_at=evaluated_at,
        )

        return Response({
            "success": True,
            "message": "Resume matching created",
            "data": ResumeMatchingSerializer(rm).data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# LIST RESUME MATCHINGS
# GET /api/resume-matchings/
# ============================================================
@api_view(["GET"])
def resume_matching_list(request):

    items = ResumeMatching.objects.select_related(
        "application",
        "application__candidate",
        "application__candidate__user",
        "application__job",
    ).all()

    serializer = ResumeMatchingSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Resume matchings fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# ============================================================
# GET ONE RESUME MATCHING
# GET /api/resume-matchings/<matching_id>/
# ============================================================
@api_view(["GET"])
def resume_matching_detail(request, matching_id):

    rm = get_object_or_404(
        ResumeMatching.objects.select_related(
            "application__candidate__user",
            "application__job",
        ),
        pk=matching_id,
    )

    return Response({
        "success": True,
        "message": "Resume matching fetched",
        "data": ResumeMatchingSerializer(rm).data,
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE RESUME MATCHING
# PUT / PATCH /api/resume-matchings/<matching_id>/update/
# ============================================================
@api_view(["PUT", "PATCH"])
def resume_matching_update(request, matching_id):

    rm = get_object_or_404(ResumeMatching, pk=matching_id)

    serializer = ResumeMatchingSerializer(
        rm,
        data=request.data,
        partial=True,
    )

    if serializer.is_valid():
        validated = serializer.validated_data
        status_val = validated.get("status", rm.status)

        # Auto-set evaluated_at when completed
        if status_val == "completed" and not rm.evaluated_at:
            rm.evaluated_at = timezone.now()

        serializer.save()

        return Response({
            "success": True,
            "message": "Resume matching updated",
            "data": {"matching_id": rm.matching_id},
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# DELETE RESUME MATCHING
# DELETE /api/resume-matchings/<matching_id>/delete/
# ============================================================
@api_view(["DELETE"])
def resume_matching_delete(request, matching_id):

    rm = get_object_or_404(ResumeMatching, pk=matching_id)

    rm.delete()

    return Response({
        "success": True,
        "message": "Resume matching deleted",
        "data": None,
    }, status=status.HTTP_200_OK)
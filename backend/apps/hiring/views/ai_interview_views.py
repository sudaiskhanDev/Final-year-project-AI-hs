from django.utils import timezone
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.recruitment.models import Application
from apps.hiring.models import AIInterview
from apps.hiring.serializers.ai_interview_serializers import (
    AIInterviewSerializer,
)


# ============================================================
# CREATE AI INTERVIEW
# POST /api/ai-interviews/create/
# ============================================================
@api_view(["POST"])
def ai_interview_create(request):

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

    data = request.data.copy()
    # Legacy interview_mode / interview_status validation serializer handle karega
    serializer = AIInterviewSerializer(data=data)

    if serializer.is_valid():
        # Auto timestamps
        validated = serializer.validated_data
        status_val = validated.get("interview_status", "pending")
        started_at = validated.get("started_at")
        completed_at = validated.get("completed_at")

        if status_val == "in_progress" and not started_at:
            started_at = timezone.now()
        if status_val == "completed" and not completed_at:
            completed_at = timezone.now()

        interview = serializer.save(
            application=application,
            started_at=started_at,
            completed_at=completed_at,
        )

        return Response({
            "success": True,
            "message": "Interview created",
            "data": AIInterviewSerializer(interview).data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# LIST AI INTERVIEWS
# GET /api/ai-interviews/
# ============================================================
@api_view(["GET"])
def ai_interview_list(request):

    items = AIInterview.objects.select_related(
        "application",
        "application__candidate",
        "application__candidate__user",
        "application__job",
    ).all()

    serializer = AIInterviewSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Interviews fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# ============================================================
# GET ONE AI INTERVIEW
# GET /api/ai-interviews/<interview_id>/
# ============================================================
@api_view(["GET"])
def ai_interview_detail(request, interview_id):

    interview = get_object_or_404(
        AIInterview.objects.select_related(
            "application__candidate__user",
            "application__job",
        ),
        pk=interview_id,
    )

    return Response({
        "success": True,
        "message": "Interview fetched",
        "data": AIInterviewSerializer(interview).data,
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE AI INTERVIEW
# PUT / PATCH /api/ai-interviews/<interview_id>/update/
# ============================================================
@api_view(["PUT", "PATCH"])
def ai_interview_update(request, interview_id):

    interview = get_object_or_404(AIInterview, pk=interview_id)

    serializer = AIInterviewSerializer(
        interview,
        data=request.data,
        partial=True,
    )

    if serializer.is_valid():
        validated = serializer.validated_data

        # Auto-set timestamps on status change
        status_val = validated.get("interview_status", interview.interview_status)

        if status_val == "in_progress" and not interview.started_at:
            interview.started_at = timezone.now()
        if status_val == "completed" and not interview.completed_at:
            interview.completed_at = timezone.now()

        serializer.save()

        return Response({
            "success": True,
            "message": "Interview updated",
            "data": {"interview_id": interview.interview_id},
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# DELETE AI INTERVIEW
# DELETE /api/ai-interviews/<interview_id>/delete/
# ============================================================
@api_view(["DELETE"])
def ai_interview_delete(request, interview_id):

    interview = get_object_or_404(AIInterview, pk=interview_id)

    interview.delete()

    return Response({
        "success": True,
        "message": "Interview deleted",
        "data": None,
    }, status=status.HTTP_200_OK)
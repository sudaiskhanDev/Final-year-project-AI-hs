from django.utils import timezone
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.hiring.models import AIInterview, VideoAnalysis
from apps.hiring.serializers.video_analysis_serializers import (
    VideoAnalysisSerializer,
)


# ============================================================
# CREATE VIDEO ANALYSIS
# POST /api/video-analyses/create/
# ============================================================
@api_view(["POST"])
def video_analysis_create(request):

    interview_id = request.data.get("interview_id")

    if not interview_id:
        return Response({
            "success": False,
            "message": "interview_id is required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        interview = AIInterview.objects.get(pk=interview_id)
    except (AIInterview.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Interview not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # OneToOne duplicate check
    if VideoAnalysis.objects.filter(interview=interview).exists():
        return Response({
            "success": False,
            "message": "Video analysis already exists for this interview",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)

    serializer = VideoAnalysisSerializer(data=request.data)

    if serializer.is_valid():
        va = serializer.save(
            interview=interview,
            analyzed_at=timezone.now(),
        )

        return Response({
            "success": True,
            "message": "Video analysis created",
            "data": VideoAnalysisSerializer(va).data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# LIST VIDEO ANALYSES
# GET /api/video-analyses/
# ============================================================
@api_view(["GET"])
def video_analysis_list(request):

    items = VideoAnalysis.objects.select_related(
        "interview",
        "interview__application",
        "interview__application__candidate",
        "interview__application__candidate__user",
        "interview__application__job",
    ).all()

    serializer = VideoAnalysisSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Video analyses fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# ============================================================
# GET ONE VIDEO ANALYSIS
# GET /api/video-analyses/<analysis_id>/
# ============================================================
@api_view(["GET"])
def video_analysis_detail(request, analysis_id):

    va = get_object_or_404(
        VideoAnalysis.objects.select_related(
            "interview__application__candidate__user",
            "interview__application__job",
        ),
        pk=analysis_id,
    )

    return Response({
        "success": True,
        "message": "Video analysis fetched",
        "data": VideoAnalysisSerializer(va).data,
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE VIDEO ANALYSIS
# PUT / PATCH /api/video-analyses/<analysis_id>/update/
# ============================================================
@api_view(["PUT", "PATCH"])
def video_analysis_update(request, analysis_id):

    va = get_object_or_404(VideoAnalysis, pk=analysis_id)

    serializer = VideoAnalysisSerializer(
        va,
        data=request.data,
        partial=True,
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Video analysis updated",
            "data": {"analysis_id": va.analysis_id},
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# DELETE VIDEO ANALYSIS
# DELETE /api/video-analyses/<analysis_id>/delete/
# ============================================================
@api_view(["DELETE"])
def video_analysis_delete(request, analysis_id):

    va = get_object_or_404(VideoAnalysis, pk=analysis_id)

    va.delete()

    return Response({
        "success": True,
        "message": "Video analysis deleted",
        "data": None,
    }, status=status.HTTP_200_OK)
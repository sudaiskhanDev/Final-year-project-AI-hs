
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.accounts.models import CandidateProfile
from apps.candidates.models import Resume
from apps.candidates.serializers.resume_serializers import (
    ResumeSerializer,
)


# CREATE: Candidate ka resume upload karke database mein record create karta hai.
@api_view(["POST"])
def resume_create(request):

    candidate_id = request.data.get("candidate_id")

    if not candidate_id:
        return Response({
            "success": False,
            "message": "candidate_id is required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    # Candidate profile verify karta hai.
    try:
        candidate = CandidateProfile.objects.get(pk=candidate_id)
    except (CandidateProfile.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Candidate profile not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # Serializer file type aur file size validate karega.
    serializer = ResumeSerializer(
        data=request.data,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Resume uploaded successfully",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# LIST: Database mein mojood tamam resumes retrieve karta hai.
@api_view(["GET"])
def resume_list(request):

    items = Resume.objects.select_related(
        "candidate",
        "candidate__user",
    ).all()

    serializer = ResumeSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Resumes fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# DETAIL: Resume ID ke through specific resume ki details retrieve karta hai.
@api_view(["GET"])
def resume_detail(request, resume_id):

    item = get_object_or_404(
        Resume.objects.select_related(
            "candidate",
            "candidate__user",
        ),
        pk=resume_id,
    )

    serializer = ResumeSerializer(item)

    return Response({
        "success": True,
        "message": "Resume fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# UPDATE: Existing resume record ko update karta hai.
# Nayi file provide karne par serializer usay validate aur save karega.
@api_view(["PUT", "PATCH"])
def resume_update(request, resume_id):

    item = get_object_or_404(
        Resume,
        pk=resume_id,
    )

    serializer = ResumeSerializer(
        item,
        data=request.data,
        partial=True,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Resume updated successfully",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# DELETE: Database se resume record delete karta hai.
@api_view(["DELETE"])
def resume_delete(request, resume_id):

    item = get_object_or_404(
        Resume,
        pk=resume_id,
    )

    item.delete()

    return Response({
        "success": True,
        "message": "Resume deleted successfully",
        "data": None,
    }, status=status.HTTP_200_OK)

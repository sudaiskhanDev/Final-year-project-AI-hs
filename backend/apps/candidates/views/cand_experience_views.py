
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.accounts.models import CandidateProfile
from apps.candidates.models import CandExperience
from apps.candidates.serializers.cand_experience_serializers import (
    CandExperienceSerializer,
)


# CREATE EXPERIENCE
@api_view(["POST"])
def experience_create(request):

    candidate_id = request.data.get("candidate_id")

    if not candidate_id:
        return Response({
            "success": False,
            "message": "candidate_id is required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        candidate = CandidateProfile.objects.get(pk=candidate_id)
    except (CandidateProfile.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Candidate profile not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = CandExperienceSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Experience created",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# LIST EXPERIENCES
@api_view(["GET"])
def experience_list(request):

    items = CandExperience.objects.select_related(
        "candidate",
        "candidate__user",
    ).all()

    serializer = CandExperienceSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Experiences fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# EXPERIENCE DETAIL
@api_view(["GET"])
def experience_detail(request, exp_id):

    experience = get_object_or_404(
        CandExperience.objects.select_related(
            "candidate",
            "candidate__user",
        ),
        pk=exp_id,
    )

    serializer = CandExperienceSerializer(experience)

    return Response({
        "success": True,
        "message": "Experience fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# UPDATE EXPERIENCE
@api_view(["PUT", "PATCH"])
def experience_update(request, exp_id):

    experience = get_object_or_404(
        CandExperience,
        pk=exp_id,
    )

    serializer = CandExperienceSerializer(
        experience,
        data=request.data,
        partial=True,
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Experience updated",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# DELETE EXPERIENCE
@api_view(["DELETE"])
def experience_delete(request, exp_id):

    experience = get_object_or_404(
        CandExperience,
        pk=exp_id,
    )

    experience.delete()

    return Response({
        "success": True,
        "message": "Experience deleted",
        "data": None,
    }, status=status.HTTP_200_OK)

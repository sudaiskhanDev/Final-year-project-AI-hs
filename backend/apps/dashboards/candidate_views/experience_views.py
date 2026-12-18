
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import CandidateProfile
from apps.candidates.models import CandExperience
from apps.candidates.serializers.cand_experience_serializers import (
    CandExperienceSerializer,
)


# --------------------------------------------------
# HELPER: Current candidate verification
# --------------------------------------------------

def get_current_candidate(request):

    user = request.user

    if not user.is_authenticated:
        return None, Response({
            "success": False,
            "message": "Authentication required.",
            "data": None,
        }, status=status.HTTP_401_UNAUTHORIZED)

    if user.role != "candidate":
        return None, Response({
            "success": False,
            "message": "Access denied. Candidate account required.",
            "data": None,
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        candidate = CandidateProfile.objects.get(user=user)
        return candidate, None

    except CandidateProfile.DoesNotExist:
        return None, Response({
            "success": False,
            "message": "Candidate profile not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)


# --------------------------------------------------
# 1. GET: All current candidate experiences
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_my_experiences(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    experiences = CandExperience.objects.select_related(
        "candidate",
        "candidate__user",
    ).filter(candidate=candidate)

    serializer = CandExperienceSerializer(
        experiences,
        many=True,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    return Response({
        "success": True,
        "message": "Your experiences fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 2. POST: Add a new experience
# --------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def candidate_add_experience(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    serializer = CandExperienceSerializer(
        data=request.data,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    if not serializer.is_valid():
        return Response({
            "success": False,
            "message": "Experience validation failed.",
            "data": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Experience added successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    except IntegrityError:
        return Response({
            "success": False,
            "message": "Unable to add this experience.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------
# 3. GET: Specific candidate experience
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_experience_detail(request, exp_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    experience = get_object_or_404(
        CandExperience.objects.select_related(
            "candidate",
            "candidate__user",
        ),
        candidate=candidate,
        exp_id=exp_id,
    )

    serializer = CandExperienceSerializer(
        experience,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    return Response({
        "success": True,
        "message": "Experience fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 4. PATCH: Update existing experience
# --------------------------------------------------

@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def candidate_update_experience(request, exp_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    experience = get_object_or_404(
        CandExperience.objects.select_related("candidate"),
        candidate=candidate,
        exp_id=exp_id,
    )

    serializer = CandExperienceSerializer(
        experience,
        data=request.data,
        partial=True,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    if not serializer.is_valid():
        return Response({
            "success": False,
            "message": "Experience validation failed.",
            "data": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Experience updated successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    except IntegrityError:
        return Response({
            "success": False,
            "message": "Unable to update this experience.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------
# 5. DELETE: Remove candidate experience
# --------------------------------------------------

@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def candidate_delete_experience(request, exp_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    experience = get_object_or_404(
        CandExperience,
        candidate=candidate,
        exp_id=exp_id,
    )

    experience.delete()

    return Response({
        "success": True,
        "message": "Experience removed successfully.",
        "data": None,
    }, status=status.HTTP_200_OK)

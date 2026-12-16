
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import CandidateProfile
from apps.candidates.models import CandidateSkill
from apps.candidates.serializers.cand_skill_serializers import (
    CandidateSkillSerializer,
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
# 1. GET: All current candidate skills
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_my_skills(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    skills = CandidateSkill.objects.select_related(
        "candidate",
        "candidate__user",
        "skill",
    ).filter(candidate=candidate)

    serializer = CandidateSkillSerializer(
        skills,
        many=True,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    return Response({
        "success": True,
        "message": "Your skills fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 2. POST: Add a new skill
# --------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def candidate_add_skill(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    serializer = CandidateSkillSerializer(
        data=request.data,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    if not serializer.is_valid():
        return Response({
            "success": False,
            "message": "Skill validation failed.",
            "data": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Skill added successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    except IntegrityError:
        return Response({
            "success": False,
            "message": "This skill is already added to your profile.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------
# 3. GET: Specific candidate skill
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_skill_detail(request, candidate_skill_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    skill = get_object_or_404(
        CandidateSkill.objects.select_related(
            "skill",
            "candidate__user",
        ),
        candidate=candidate,
        candidate_skill_id=candidate_skill_id,
    )

    serializer = CandidateSkillSerializer(
        skill,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    return Response({
        "success": True,
        "message": "Skill fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 4. PATCH: Update existing skill
# --------------------------------------------------

@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def candidate_update_skill(request, candidate_skill_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    skill = get_object_or_404(
        CandidateSkill.objects.select_related("skill"),
        candidate=candidate,
        candidate_skill_id=candidate_skill_id,
    )

    serializer = CandidateSkillSerializer(
        skill,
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
            "message": "Skill validation failed.",
            "data": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Skill updated successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    except IntegrityError:
        return Response({
            "success": False,
            "message": "This skill is already added to your profile.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------
# 5. DELETE: Remove candidate skill
# --------------------------------------------------

@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def candidate_delete_skill(request, candidate_skill_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    skill = get_object_or_404(
        CandidateSkill,
        candidate=candidate,
        candidate_skill_id=candidate_skill_id,
    )

    skill.delete()

    return Response({
        "success": True,
        "message": "Skill removed successfully.",
        "data": None,
    }, status=status.HTTP_200_OK)

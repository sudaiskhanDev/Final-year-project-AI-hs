
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.accounts.models import CandidateProfile
from apps.masterdata.models import Skill
from apps.candidates.models import CandidateSkill
from apps.candidates.serializers.cand_skill_serializers import (
    CandidateSkillSerializer,
)


# CREATE: Candidate ke profile mein skill add karta hai.
@api_view(["POST"])
def cand_skill_create(request):

    candidate_id = request.data.get("candidate_id")
    skill_id = request.data.get("skill_id")

    if not candidate_id or not skill_id:
        return Response({
            "success": False,
            "message": "candidate_id and skill_id are required",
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

    try:
        skill = Skill.objects.get(pk=skill_id)
    except (Skill.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Skill not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # Duplicate skill ko database mein save hone se rokta hai.
    if CandidateSkill.objects.filter(
        candidate=candidate,
        skill=skill,
    ).exists():
        return Response({
            "success": False,
            "message": "Candidate already has this skill",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)

    data = request.data.copy()
    data["skill"] = skill_id

    serializer = CandidateSkillSerializer(
        data=data,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Skill added successfully",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# LIST: Tamam candidates ki skills retrieve karta hai.
@api_view(["GET"])
def cand_skill_list(request):

    items = CandidateSkill.objects.select_related(
        "candidate",
        "candidate__user",
        "skill",
    ).all()

    serializer = CandidateSkillSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Candidate skills fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# DETAIL: Specific candidate skill ki details retrieve karta hai.
@api_view(["GET"])
def cand_skill_detail(request, candidate_skill_id):

    item = get_object_or_404(
        CandidateSkill.objects.select_related(
            "candidate",
            "candidate__user",
            "skill",
        ),
        pk=candidate_skill_id,
    )

    serializer = CandidateSkillSerializer(item)

    return Response({
        "success": True,
        "message": "Candidate skill fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# UPDATE: Existing candidate skill update karta hai.
@api_view(["PUT", "PATCH"])
def cand_skill_update(request, candidate_skill_id):

    item = get_object_or_404(
        CandidateSkill,
        pk=candidate_skill_id,
    )

    data = request.data.copy()

    # Legacy request field skill_id ko serializer field skill se map karta hai.
    if "skill_id" in data:
        data["skill"] = data.pop("skill_id")

    # Agar skill change ho rahi hai to duplicate check karta hai.
    new_skill_id = data.get("skill")

    if new_skill_id:
        try:
            new_skill = Skill.objects.get(pk=new_skill_id)
        except (Skill.DoesNotExist, ValueError, TypeError):
            return Response({
                "success": False,
                "message": "Skill not found",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        if CandidateSkill.objects.filter(
            candidate=item.candidate,
            skill=new_skill,
        ).exclude(pk=item.pk).exists():
            return Response({
                "success": False,
                "message": "Candidate already has this skill",
                "data": None,
            }, status=status.HTTP_409_CONFLICT)

    serializer = CandidateSkillSerializer(
        item,
        data=data,
        partial=True,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Candidate skill updated",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# DELETE: Candidate ke profile se skill remove karta hai.
@api_view(["DELETE"])
def cand_skill_delete(request, candidate_skill_id):

    item = get_object_or_404(
        CandidateSkill,
        pk=candidate_skill_id,
    )

    item.delete()

    return Response({
        "success": True,
        "message": "Candidate skill deleted",
        "data": None,
    }, status=status.HTTP_200_OK)

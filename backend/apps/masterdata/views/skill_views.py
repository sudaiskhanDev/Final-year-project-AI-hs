from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.masterdata.models import Skill
from apps.masterdata.serializers.skill_serializers import SkillSerializer


# ============================================================
# SKILLS — LIST & CREATE
# ============================================================

@api_view(["GET", "POST"])
def skill_list_create(request):

    # GET: Fetch all skills
    if request.method == "GET":

        skills = Skill.objects.all()
        serializer = SkillSerializer(skills, many=True)

        return Response(
            {
                "success": True,
                "message": "Skills fetched",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    # POST: Create skill
    serializer = SkillSerializer(data=request.data)

    if serializer.is_valid():
        skill = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Skill created",
                "data": {
                    "skill_id": skill.skill_id,
                    "skill_name": skill.skill_name,
                },
            },
            status=status.HTTP_201_CREATED,
        )

    errors = serializer.errors

    # Preserve legacy 409 response for duplicate names
    if "skill_name" in errors and any(
        "already exists" in str(error).lower()
        for error in errors["skill_name"]
    ):
        return Response(
            {
                "success": False,
                "message": "Skill already exists",
                "data": None,
            },
            status=status.HTTP_409_CONFLICT,
        )

    return Response(
        {
            "success": False,
            "message": "Validation failed",
            "data": errors,
        },
        status=status.HTTP_400_BAD_REQUEST,
    )


# ============================================================
# SKILLS — DETAIL, UPDATE & DELETE
# ============================================================

@api_view(["GET", "PUT", "PATCH", "DELETE"])
def skill_detail(request, skill_id):

    try:
        skill = Skill.objects.get(pk=skill_id)

    except Skill.DoesNotExist:
        return Response(
            {
                "success": False,
                "message": "Skill not found",
                "data": None,
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    # GET: Fetch single skill
    if request.method == "GET":

        serializer = SkillSerializer(skill)

        return Response(
            {
                "success": True,
                "message": "Skill fetched",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    # PUT/PATCH: Update skill
    if request.method in ["PUT", "PATCH"]:

        serializer = SkillSerializer(
            skill,
            data=request.data,
            partial=True,
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Skill updated",
                    "data": {
                        "skill_id": skill.skill_id,
                    },
                },
                status=status.HTTP_200_OK,
            )

        errors = serializer.errors

        if "skill_name" in errors and any(
            "already exists" in str(error).lower()
            for error in errors["skill_name"]
        ):
            return Response(
                {
                    "success": False,
                    "message": "Skill name already in use",
                    "data": None,
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "data": errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # DELETE: Delete skill
    skill.delete()

    return Response(
        {
            "success": True,
            "message": "Skill deleted",
            "data": None,
        },
        status=status.HTTP_200_OK,
    )
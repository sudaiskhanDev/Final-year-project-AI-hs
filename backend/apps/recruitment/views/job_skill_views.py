from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.masterdata.models import Skill
from apps.recruitment.models import Job, JobSkill
from apps.recruitment.serializers.job_skill_serializers import JobSkillSerializer


# CREATE JOB SKILL
@api_view(["POST"])
def job_skill_create(request):

    job_id = request.data.get("job_id")
    skill_id = request.data.get("skill_id")

    if not job_id or not skill_id:
        return Response({
            "success": False,
            "message": "job_id and skill_id are required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        job = Job.objects.get(pk=job_id)
    except (Job.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Job not found",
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

    # Duplicate check
    if JobSkill.objects.filter(job=job, skill=skill).exists():
        return Response({
            "success": False,
            "message": "This job already has this skill",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)

    data = request.data.copy()
    data["skill"] = skill_id

    serializer = JobSkillSerializer(data=data)

    if serializer.is_valid():
        serializer.save(job=job)

        return Response({
            "success": True,
            "message": "Job skill created",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# LIST JOB SKILLS
@api_view(["GET"])
def job_skill_list(request):

    items = JobSkill.objects.select_related(
        "job",
        "skill",
    ).all()

    serializer = JobSkillSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Job skills fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# JOB SKILL DETAIL
@api_view(["GET"])
def job_skill_detail(request, job_skill_id):

    item = get_object_or_404(
        JobSkill.objects.select_related("job", "skill"),
        pk=job_skill_id,
    )

    serializer = JobSkillSerializer(item)

    return Response({
        "success": True,
        "message": "Job skill fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# UPDATE JOB SKILL
@api_view(["PUT", "PATCH"])
def job_skill_update(request, job_skill_id):

    item = get_object_or_404(JobSkill, pk=job_skill_id)

    data = request.data.copy()

    # Legacy skill_id → serializer field skill
    if "skill_id" in data:
        data["skill"] = data.pop("skill_id")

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

        # Update-time duplicate check
        if JobSkill.objects.filter(
            job=item.job,
            skill=new_skill,
        ).exclude(pk=item.pk).exists():
            return Response({
                "success": False,
                "message": "This job already has this skill",
                "data": None,
            }, status=status.HTTP_409_CONFLICT)

    serializer = JobSkillSerializer(
        item,
        data=data,
        partial=True,
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Job skill updated",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# DELETE JOB SKILL
@api_view(["DELETE"])
def job_skill_delete(request, job_skill_id):

    item = get_object_or_404(JobSkill, pk=job_skill_id)

    item.delete()

    return Response({
        "success": True,
        "message": "Job skill deleted",
        "data": None,
    }, status=status.HTTP_200_OK)
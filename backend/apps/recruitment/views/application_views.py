from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.accounts.models import CandidateProfile
from apps.candidates.models import Resume
from apps.recruitment.models import Job, Application
from apps.recruitment.serializers.application_serializers import (
    ApplicationSerializer,
)


# CREATE APPLICATION
@api_view(["POST"])
def application_create(request):

    candidate_id = request.data.get("candidate_id")
    job_id = request.data.get("job_id")

    if not candidate_id or not job_id:
        return Response({
            "success": False,
            "message": "candidate_id and job_id are required",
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
        job = Job.objects.get(pk=job_id)
    except (Job.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Job not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    resume_id = request.data.get("resume_id")
    resume = None

    if resume_id:
        try:
            resume = Resume.objects.get(pk=resume_id)
        except (Resume.DoesNotExist, ValueError, TypeError):
            return Response({
                "success": False,
                "message": "Resume not found",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        if resume.candidate_id != candidate.candidate_id:
            return Response({
                "success": False,
                "message": "Resume does not belong to this candidate",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

    # Duplicate application check
    if Application.objects.filter(candidate=candidate, job=job).exists():
        return Response({
            "success": False,
            "message": "You have already applied for this job",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)

    serializer = ApplicationSerializer(
        data=request.data,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save(candidate=candidate, job=job, resume=resume)

        return Response({
            "success": True,
            "message": "Application submitted",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# LIST APPLICATIONS
@api_view(["GET"])
def application_list(request):

    items = Application.objects.select_related(
        "candidate",
        "candidate__user",
        "job",
        "resume",
    ).all()

    serializer = ApplicationSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Applications fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# APPLICATION DETAIL
@api_view(["GET"])
def application_detail(request, application_id):

    item = get_object_or_404(
        Application.objects.select_related(
            "candidate",
            "candidate__user",
            "job",
            "resume",
        ),
        pk=application_id,
    )

    serializer = ApplicationSerializer(item)

    return Response({
        "success": True,
        "message": "Application fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# UPDATE APPLICATION
@api_view(["PUT", "PATCH"])
def application_update(request, application_id):

    item = get_object_or_404(Application, pk=application_id)

    data = request.data.copy()

    # Legacy resume_id → serializer field resume
    if "resume_id" in data:
        data["resume"] = data.pop("resume_id") or None

    # Validate resume ownership if provided
    new_resume_id = data.get("resume")
    if new_resume_id:
        try:
            new_resume = Resume.objects.get(pk=new_resume_id)
        except (Resume.DoesNotExist, ValueError, TypeError):
            return Response({
                "success": False,
                "message": "Resume not found",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        if new_resume.candidate_id != item.candidate_id:
            return Response({
                "success": False,
                "message": "Resume does not belong to this candidate",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

    serializer = ApplicationSerializer(
        item,
        data=data,
        partial=True,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Application updated",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# DELETE APPLICATION
@api_view(["DELETE"])
def application_delete(request, application_id):

    item = get_object_or_404(Application, pk=application_id)

    item.delete()

    return Response({
        "success": True,
        "message": "Application deleted",
        "data": None,
    }, status=status.HTTP_200_OK)
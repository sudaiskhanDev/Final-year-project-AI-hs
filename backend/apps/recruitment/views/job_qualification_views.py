from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.masterdata.models import Qualification
from apps.recruitment.models import Job, JobQualification
from apps.recruitment.serializers.job_qualification_serializers import (
    JobQualificationSerializer,
)


# CREATE JOB QUALIFICATION
@api_view(["POST"])
def job_qualification_create(request):

    job_id = request.data.get("job_id")
    qualification_id = request.data.get("qualification_id")

    if not job_id or not qualification_id:
        return Response({
            "success": False,
            "message": "job_id and qualification_id are required",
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
        qualification = Qualification.objects.get(pk=qualification_id)
    except (Qualification.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Qualification not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # Duplicate check
    if JobQualification.objects.filter(job=job, qualification=qualification).exists():
        return Response({
            "success": False,
            "message": "This job already has this qualification",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)

    data = request.data.copy()
    data["qualification"] = qualification_id

    serializer = JobQualificationSerializer(data=data)

    if serializer.is_valid():
        serializer.save(job=job)

        return Response({
            "success": True,
            "message": "Job qualification created",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# LIST JOB QUALIFICATIONS
@api_view(["GET"])
def job_qualification_list(request):

    items = JobQualification.objects.select_related(
        "job",
        "qualification",
    ).all()

    serializer = JobQualificationSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Job qualifications fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# JOB QUALIFICATION DETAIL
@api_view(["GET"])
def job_qualification_detail(request, job_qualification_id):

    item = get_object_or_404(
        JobQualification.objects.select_related("job", "qualification"),
        pk=job_qualification_id,
    )

    serializer = JobQualificationSerializer(item)

    return Response({
        "success": True,
        "message": "Job qualification fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# UPDATE JOB QUALIFICATION
@api_view(["PUT", "PATCH"])
def job_qualification_update(request, job_qualification_id):

    item = get_object_or_404(JobQualification, pk=job_qualification_id)

    data = request.data.copy()

    # Legacy qualification_id → serializer field qualification
    if "qualification_id" in data:
        data["qualification"] = data.pop("qualification_id")

    new_qualification_id = data.get("qualification")

    if new_qualification_id:
        try:
            new_qualification = Qualification.objects.get(pk=new_qualification_id)
        except (Qualification.DoesNotExist, ValueError, TypeError):
            return Response({
                "success": False,
                "message": "Qualification not found",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        # Update-time duplicate check
        if JobQualification.objects.filter(
            job=item.job,
            qualification=new_qualification,
        ).exclude(pk=item.pk).exists():
            return Response({
                "success": False,
                "message": "This job already has this qualification",
                "data": None,
            }, status=status.HTTP_409_CONFLICT)

    serializer = JobQualificationSerializer(
        item,
        data=data,
        partial=True,
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Job qualification updated",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# DELETE JOB QUALIFICATION
@api_view(["DELETE"])
def job_qualification_delete(request, job_qualification_id):

    item = get_object_or_404(JobQualification, pk=job_qualification_id)

    item.delete()

    return Response({
        "success": True,
        "message": "Job qualification deleted",
        "data": None,
    }, status=status.HTTP_200_OK)
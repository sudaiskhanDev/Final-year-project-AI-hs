
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.accounts.models import HRProfile
from apps.recruitment.models import Job
from apps.recruitment.serializers.job_serializers import JobSerializer


# CREATE JOB
@api_view(["POST"])
def job_create(request):

    hr_id = request.data.get("hr_id")

    if not hr_id:
        return Response({
            "success": False,
            "message": "hr_id is required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        hr = HRProfile.objects.get(pk=hr_id)
    except (HRProfile.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "HR profile not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = JobSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save(hr=hr)

        return Response({
            "success": True,
            "message": "Job created",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# LIST JOBS
@api_view(["GET"])
def job_list(request):

    items = Job.objects.select_related(
        "hr",
        "hr__user",
        "category",
        "subcategory",
    ).all()

    serializer = JobSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Jobs fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# JOB DETAIL
@api_view(["GET"])
def job_detail(request, job_id):

    job = get_object_or_404(
        Job.objects.select_related(
            "hr",
            "hr__user",
            "category",
            "subcategory",
        ),
        pk=job_id,
    )

    serializer = JobSerializer(job)

    return Response({
        "success": True,
        "message": "Job fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# UPDATE JOB
@api_view(["PUT", "PATCH"])
def job_update(request, job_id):

    job = get_object_or_404(
        Job.objects.select_related(
            "hr",
            "hr__user",
            "category",
            "subcategory",
        ),
        pk=job_id,
    )

    serializer = JobSerializer(
        job,
        data=request.data,
        partial=True,
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Job updated",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# DELETE JOB
@api_view(["DELETE"])
def job_delete(request, job_id):

    job = get_object_or_404(Job, pk=job_id)

    job.delete()

    return Response({
        "success": True,
        "message": "Job deleted",
        "data": None,
    }, status=status.HTTP_200_OK)


from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import HRProfile
from apps.recruitment.models import Application
from apps.recruitment.serializers.application_serializers import (
    ApplicationSerializer,
)


# ============================================================
# HELPER: CHECK HR ROLE AND GET HR PROFILE
# ============================================================

def get_current_hr(request):

    if request.user.role != "hr":
        return None, Response({
            "success": False,
            "message": "HR account required.",
            "data": None,
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        hr = HRProfile.objects.get(user=request.user)

    except HRProfile.DoesNotExist:
        return None, Response({
            "success": False,
            "message": "HR profile not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    return hr, None


# ============================================================
# HELPER: HR APPLICATION QUERYSET
# Only applications of jobs posted by current HR
# ============================================================

def get_hr_applications_queryset(hr):

    return (
        Application.objects
        .filter(job__hr=hr)
        .select_related(
            "candidate",
            "candidate__user",
            "job",
            "job__category",
            "job__subcategory",
            "resume",
        )
        .prefetch_related(
            "job__skills__skill",
            "job__qualifications__qualification",
        )
        .order_by("-applied_at")
    )


# ============================================================
# 1. HR APPLICATIONS LIST
# GET /api/dashboards/hr/applications/
# ============================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def hr_applications_list(request):

    hr, error_response = get_current_hr(request)

    if error_response:
        return error_response

    applications = get_hr_applications_queryset(hr)

    serializer = ApplicationSerializer(
        applications,
        many=True,
        context={"request": request},
    )

    return Response({
        "success": True,
        "message": "HR applications fetched successfully.",
        "total": applications.count(),
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# ============================================================
# 2. HR APPLICATION DETAIL
# GET /api/dashboards/hr/applications/<application_id>/
# ============================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def hr_application_detail(request, application_id):

    hr, error_response = get_current_hr(request)

    if error_response:
        return error_response

    application = get_object_or_404(
        get_hr_applications_queryset(hr),
        application_id=application_id,
    )

    serializer = ApplicationSerializer(
        application,
        context={"request": request},
    )

    return Response({
        "success": True,
        "message": "Application details fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)

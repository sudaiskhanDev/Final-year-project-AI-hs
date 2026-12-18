
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import CandidateProfile
from apps.candidates.models import CandidateQualification
from apps.candidates.serializers.cand_qualification_serializers import (
    CandidateQualificationSerializer,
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
# 1. GET: All current candidate qualifications
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_my_qualifications(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    qualifications = CandidateQualification.objects.select_related(
        "candidate",
        "candidate__user",
        "qualification",
    ).filter(candidate=candidate)

    serializer = CandidateQualificationSerializer(
        qualifications,
        many=True,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    return Response({
        "success": True,
        "message": "Your qualifications fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 2. POST: Add a new qualification
# --------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def candidate_add_qualification(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    serializer = CandidateQualificationSerializer(
        data=request.data,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    if not serializer.is_valid():
        return Response({
            "success": False,
            "message": "Qualification validation failed.",
            "data": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Qualification added successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    except IntegrityError:
        return Response({
            "success": False,
            "message": "You already have this qualification.",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)


# --------------------------------------------------
# 3. GET: Specific candidate qualification
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_qualification_detail(request, cq_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    qualification = get_object_or_404(
        CandidateQualification.objects.select_related(
            "candidate",
            "candidate__user",
            "qualification",
        ),
        candidate=candidate,
        cq_id=cq_id,
    )

    serializer = CandidateQualificationSerializer(
        qualification,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    return Response({
        "success": True,
        "message": "Qualification fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 4. PATCH: Update existing qualification
# --------------------------------------------------

@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def candidate_update_qualification(request, cq_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    qualification = get_object_or_404(
        CandidateQualification,
        candidate=candidate,
        cq_id=cq_id,
    )

    serializer = CandidateQualificationSerializer(
        qualification,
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
            "message": "Qualification validation failed.",
            "data": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Qualification updated successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    except IntegrityError:
        return Response({
            "success": False,
            "message": "You already have this qualification.",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)


# --------------------------------------------------
# 5. DELETE: Remove candidate qualification
# --------------------------------------------------

@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def candidate_delete_qualification(request, cq_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    qualification = get_object_or_404(
        CandidateQualification,
        candidate=candidate,
        cq_id=cq_id,
    )

    qualification.delete()

    return Response({
        "success": True,
        "message": "Qualification removed successfully.",
        "data": None,
    }, status=status.HTTP_200_OK)

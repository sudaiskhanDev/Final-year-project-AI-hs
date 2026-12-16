
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from apps.accounts.models import CandidateProfile
from apps.candidates.models import Resume
from apps.candidates.serializers.resume_serializers import (
    ResumeSerializer,
)


# --------------------------------------------------
# HELPER: Current logged-in candidate verify karna
# --------------------------------------------------

def get_current_candidate(request):

    user = request.user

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
# 1. GET: Current candidate ke tamam resumes
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_my_resumes(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    resumes = Resume.objects.select_related(
        "candidate",
        "candidate__user",
    ).filter(candidate=candidate)

    serializer = ResumeSerializer(resumes, many=True)

    return Response({
        "success": True,
        "message": "Your resumes fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 2. POST: Current candidate ka resume upload karna
# --------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def candidate_upload_resume(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    serializer = ResumeSerializer(
        data=request.data,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Resume uploaded successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Resume validation failed.",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------
# 3. GET: Specific resume ki details
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_resume_detail(request, resume_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    resume = get_object_or_404(
        Resume.objects.select_related(
            "candidate",
            "candidate__user",
        ).filter(candidate=candidate),
        resume_id=resume_id,
    )

    serializer = ResumeSerializer(resume)

    return Response({
        "success": True,
        "message": "Resume fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 4. PATCH: Specific resume update / replace file
# --------------------------------------------------

@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def candidate_update_resume(request, resume_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    resume = get_object_or_404(
        Resume.objects.filter(candidate=candidate),
        resume_id=resume_id,
    )

    serializer = ResumeSerializer(
        resume,
        data=request.data,
        partial=True,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Resume updated successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Resume validation failed.",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------
# 5. DELETE: Specific resume delete karna
# --------------------------------------------------

@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def candidate_delete_resume(request, resume_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    resume = get_object_or_404(
        Resume.objects.filter(candidate=candidate),
        resume_id=resume_id,
    )

    resume.delete()

    return Response({
        "success": True,
        "message": "Resume deleted successfully.",
        "data": None,
    }, status=status.HTTP_200_OK)

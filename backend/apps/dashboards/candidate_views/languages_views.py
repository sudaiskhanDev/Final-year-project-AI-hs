
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import CandidateProfile
from apps.candidates.models import CandLanguage
from apps.candidates.serializers.cand_language_serializers import (
    CandLanguageSerializer,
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
# 1. GET: All current candidate languages
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_my_languages(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    languages = CandLanguage.objects.select_related(
        "candidate",
        "candidate__user",
        "language",
    ).filter(candidate=candidate)

    serializer = CandLanguageSerializer(
        languages,
        many=True,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    return Response({
        "success": True,
        "message": "Your languages fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 2. POST: Add a new language
# --------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def candidate_add_language(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    serializer = CandLanguageSerializer(
        data=request.data,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    if not serializer.is_valid():
        return Response({
            "success": False,
            "message": "Language validation failed.",
            "data": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Language added successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    except IntegrityError:
        return Response({
            "success": False,
            "message": "This language is already added to your profile.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------
# 3. GET: Specific candidate language
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_language_detail(request, cand_lang_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    language = get_object_or_404(
        CandLanguage.objects.select_related(
            "language",
            "candidate__user",
        ),
        candidate=candidate,
        cand_lang_id=cand_lang_id,
    )

    serializer = CandLanguageSerializer(
        language,
        context={
            "request": request,
            "candidate": candidate,
        },
    )

    return Response({
        "success": True,
        "message": "Language fetched successfully.",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# --------------------------------------------------
# 4. PATCH: Update language proficiency
# --------------------------------------------------

@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def candidate_update_language(request, cand_lang_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    language = get_object_or_404(
        CandLanguage.objects.select_related("language"),
        candidate=candidate,
        cand_lang_id=cand_lang_id,
    )

    serializer = CandLanguageSerializer(
        language,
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
            "message": "Language validation failed.",
            "data": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Language updated successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    except IntegrityError:
        return Response({
            "success": False,
            "message": "This language is already added to your profile.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------
# 5. DELETE: Remove candidate language
# --------------------------------------------------

@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def candidate_delete_language(request, cand_lang_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    language = get_object_or_404(
        CandLanguage,
        candidate=candidate,
        cand_lang_id=cand_lang_id,
    )

    language.delete()

    return Response({
        "success": True,
        "message": "Language removed successfully.",
        "data": None,
    }, status=status.HTTP_200_OK)

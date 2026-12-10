
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.accounts.models import CandidateProfile
from apps.masterdata.models import Language
from apps.candidates.models import CandLanguage
from apps.candidates.serializers.cand_language_serializers import (
    CandLanguageSerializer,
)


# CREATE: Candidate ke profile mein language add karta hai.
@api_view(["POST"])
def candidate_language_create(request):

    candidate_id = request.data.get("candidate_id")
    lang_id = request.data.get("lang_id")

    if not candidate_id or not lang_id:
        return Response({
            "success": False,
            "message": "candidate_id and lang_id are required",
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
        language = Language.objects.get(pk=lang_id)
    except (Language.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Language not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # Duplicate language ko add hone se rokta hai.
    if CandLanguage.objects.filter(
        candidate=candidate,
        language=language,
    ).exists():
        return Response({
            "success": False,
            "message": "Candidate already has this language",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)

    data = request.data.copy()
    data["language"] = lang_id

    serializer = CandLanguageSerializer(
        data=data,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Language added successfully",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# LIST: Tamam candidate languages retrieve karta hai.
@api_view(["GET"])
def candidate_language_list(request):

    items = CandLanguage.objects.select_related(
        "candidate",
        "candidate__user",
        "language",
    ).all()

    serializer = CandLanguageSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Candidate languages fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# DETAIL: Specific candidate language ki details retrieve karta hai.
@api_view(["GET"])
def candidate_language_detail(request, cand_lang_id):

    item = get_object_or_404(
        CandLanguage.objects.select_related(
            "candidate",
            "candidate__user",
            "language",
        ),
        pk=cand_lang_id,
    )

    serializer = CandLanguageSerializer(item)

    return Response({
        "success": True,
        "message": "Candidate language fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# UPDATE: Existing candidate language aur proficiency update karta hai.
@api_view(["PUT", "PATCH"])
def candidate_language_update(request, cand_lang_id):

    item = get_object_or_404(
        CandLanguage,
        pk=cand_lang_id,
    )

    data = request.data.copy()

    # Legacy lang_id ko serializer field language se map karta hai.
    if "lang_id" in data:
        data["language"] = data.pop("lang_id")

    new_language_id = data.get("language")

    if new_language_id:
        try:
            new_language = Language.objects.get(pk=new_language_id)
        except (Language.DoesNotExist, ValueError, TypeError):
            return Response({
                "success": False,
                "message": "Language not found",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        # Update ke waqt duplicate language check karta hai.
        if CandLanguage.objects.filter(
            candidate=item.candidate,
            language=new_language,
        ).exclude(pk=item.pk).exists():
            return Response({
                "success": False,
                "message": "Candidate already has this language",
                "data": None,
            }, status=status.HTTP_409_CONFLICT)

    serializer = CandLanguageSerializer(
        item,
        data=data,
        partial=True,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Candidate language updated",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# DELETE: Candidate ke profile se language remove karta hai.
@api_view(["DELETE"])
def candidate_language_delete(request, cand_lang_id):

    item = get_object_or_404(
        CandLanguage,
        pk=cand_lang_id,
    )

    item.delete()

    return Response({
        "success": True,
        "message": "Candidate language deleted",
        "data": None,
    }, status=status.HTTP_200_OK)

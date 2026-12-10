
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from apps.accounts.models import CandidateProfile
from apps.masterdata.models import Qualification
from apps.candidates.models import CandidateQualification
from apps.candidates.serializers.cand_qualification_serializers import (
    CandidateQualificationSerializer,
)


# CREATE: Candidate ke profile mein qualification add karta hai.
@api_view(["POST"])
def candidate_qualification_create(request):

    candidate_id = request.data.get("candidate_id")
    qualification_id = request.data.get("qualification_id")

    if not candidate_id or not qualification_id:
        return Response({
            "success": False,
            "message": "candidate_id and qualification_id are required",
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
        qualification = Qualification.objects.get(pk=qualification_id)
    except (Qualification.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Qualification not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # Duplicate qualification ko add hone se rokta hai.
    if CandidateQualification.objects.filter(
        candidate=candidate,
        qualification=qualification,
    ).exists():
        return Response({
            "success": False,
            "message": "Candidate already has this qualification",
            "data": None,
        }, status=status.HTTP_409_CONFLICT)

    data = request.data.copy()
    data["qualification"] = qualification_id

    serializer = CandidateQualificationSerializer(
        data=data,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save(candidate=candidate)

        return Response({
            "success": True,
            "message": "Qualification added successfully",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# LIST: Tamam candidate qualifications retrieve karta hai.
@api_view(["GET"])
def candidate_qualification_list(request):

    items = CandidateQualification.objects.select_related(
        "candidate",
        "candidate__user",
        "qualification",
    ).all()

    serializer = CandidateQualificationSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Candidate qualifications fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# DETAIL: Specific candidate qualification ki details retrieve karta hai.
@api_view(["GET"])
def candidate_qualification_detail(request, cq_id):

    item = get_object_or_404(
        CandidateQualification.objects.select_related(
            "candidate",
            "candidate__user",
            "qualification",
        ),
        pk=cq_id,
    )

    serializer = CandidateQualificationSerializer(item)

    return Response({
        "success": True,
        "message": "Candidate qualification fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# UPDATE: Existing candidate qualification update karta hai.
@api_view(["PUT", "PATCH"])
def candidate_qualification_update(request, cq_id):

    item = get_object_or_404(
        CandidateQualification,
        pk=cq_id,
    )

    data = request.data.copy()

    # Legacy qualification_id ko serializer field qualification se map karta hai.
    if "qualification_id" in data:
        data["qualification"] = data.pop("qualification_id")

    new_qualification_id = data.get("qualification")

    if new_qualification_id:
        try:
            new_qualification = Qualification.objects.get(
                pk=new_qualification_id
            )
        except (Qualification.DoesNotExist, ValueError, TypeError):
            return Response({
                "success": False,
                "message": "Qualification not found",
                "data": None,
            }, status=status.HTTP_404_NOT_FOUND)

        # Update ke waqt duplicate qualification check karta hai.
        if CandidateQualification.objects.filter(
            candidate=item.candidate,
            qualification=new_qualification,
        ).exclude(pk=item.pk).exists():
            return Response({
                "success": False,
                "message": "Candidate already has this qualification",
                "data": None,
            }, status=status.HTTP_409_CONFLICT)

    serializer = CandidateQualificationSerializer(
        item,
        data=data,
        partial=True,
        context={"request": request},
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Candidate qualification updated",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# DELETE: Candidate ke profile se qualification remove karta hai.
@api_view(["DELETE"])
def candidate_qualification_delete(request, cq_id):

    item = get_object_or_404(
        CandidateQualification,
        pk=cq_id,
    )

    item.delete()

    return Response({
        "success": True,
        "message": "Candidate qualification deleted",
        "data": None,
    }, status=status.HTTP_200_OK)

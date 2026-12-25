
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import User, CandidateProfile
from apps.accounts.serializers.candidate_profile_serializers import CandidateProfileSerializer


# ============================================================
# CREATE CANDIDATE PROFILE
# POST /api/candidate-profiles/create/
# ============================================================
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def candidate_profile_create(request):

    user_id = request.data.get("user_id")

    if not user_id:
        return Response({
            "success": False,
            "message": "user_id is required",
            "data": None
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = User.objects.get(pk=user_id)

    except User.DoesNotExist:
        return Response({
            "success": False,
            "message": "User not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    if user.role != "candidate":
        return Response({
            "success": False,
            "message": f"User role must be 'candidate' (current: {user.role})",
            "data": None
        }, status=status.HTTP_400_BAD_REQUEST)

    if CandidateProfile.objects.filter(user=user).exists():
        return Response({
            "success": False,
            "message": "Candidate profile already exists for this user",
            "data": None
        }, status=status.HTTP_409_CONFLICT)

    serializer = CandidateProfileSerializer(data={
        "user": user.user_id,
        "date_of_birth": request.data.get("date_of_birth"),
        "gender": request.data.get("gender"),
        "address": request.data.get("address"),
        "professional_headline": request.data.get("professional_headline"),
        "professional_summary": request.data.get("professional_summary"),
        "profile_picture": request.FILES.get("profile_picture")
    })

    if serializer.is_valid():
        profile = serializer.save()

        return Response({
            "success": True,
            "message": "Candidate profile created",
            "data": serializer.data
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# LIST CANDIDATE PROFILES
# GET /api/candidate-profiles/
# ============================================================
@api_view(["GET"])
def candidate_profile_list(request):

    profiles = CandidateProfile.objects.select_related("user").all()

    serializer = CandidateProfileSerializer(
        profiles,
        many=True,
        context={"request": request}
    )

    return Response({
        "success": True,
        "message": "Candidate profiles fetched",
        "data": serializer.data
    }, status=status.HTTP_200_OK)


# ============================================================
# GET ONE CANDIDATE PROFILE
# GET /api/candidate-profiles/<candidate_id>/
# ============================================================
@api_view(["GET"])
def candidate_profile_detail(request, candidate_id):

    try:
        profile = CandidateProfile.objects.select_related("user").get(
            pk=candidate_id
        )

    except CandidateProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "Candidate profile not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = CandidateProfileSerializer(
        profile,
        context={"request": request}
    )

    return Response({
        "success": True,
        "message": "Candidate profile fetched",
        "data": {
            "candidate_id": profile.candidate_id,
            "user_id": profile.user.user_id,
            "full_name": profile.user.full_name,
            "email": profile.user.email,
            "phone_no": profile.user.phone_no,
            "date_of_birth": profile.date_of_birth,
            "gender": profile.gender,
            "address": profile.address,
            "professional_headline": profile.professional_headline,
            "professional_summary": profile.professional_summary,
            "profile_picture": serializer.data.get("profile_picture"),
            "created_at": profile.created_at
        }
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE CANDIDATE PROFILE
# PUT /api/candidate-profiles/<candidate_id>/update/
# ============================================================
@api_view(["PUT", "PATCH"])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def candidate_profile_update(request, candidate_id):

    try:
        profile = CandidateProfile.objects.get(pk=candidate_id)

    except CandidateProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "Candidate profile not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = CandidateProfileSerializer(
        profile,
        data=request.data,
        partial=(request.method == "PATCH"),
        context={"request": request}
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Candidate profile updated",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# DELETE CANDIDATE PROFILE
# DELETE /api/candidate-profiles/<candidate_id>/delete/
# ============================================================
@api_view(["DELETE"])
def candidate_profile_delete(request, candidate_id):

    try:
        profile = CandidateProfile.objects.get(pk=candidate_id)

    except CandidateProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "Candidate profile not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    profile.delete()

    return Response({
        "success": True,
        "message": "Candidate profile deleted",
        "data": None
    }, status=status.HTTP_200_OK)

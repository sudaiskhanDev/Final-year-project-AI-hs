from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import CandidateProfile


# ============================================================
# GET MY PROFILE
# GET /api/dashboards/candidate/my-profile/
# ============================================================
@api_view(["GET"])
# @permission_classes([IsAuthenticated])   # ← production mein uncomment karo
def candidate_my_profile(request):

    user = request.user

    # Auth check (testing ke liye manual — production mein permission_classes use karo)
    if not user or not user.is_authenticated:
        return Response({
            "success": False,
            "message": "Authentication required.",
            "data": None,
        }, status=status.HTTP_401_UNAUTHORIZED)

    if user.role != "candidate":
        return Response({
            "success": False,
            "message": "Candidate access required.",
            "data": None,
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        profile = CandidateProfile.objects.select_related("user").get(user=user)
    except CandidateProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "Candidate profile not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    return Response({
        "success": True,
        "message": "Candidate profile fetched successfully.",
        "data": {
            "candidate_id": profile.candidate_id,
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "phone_no": user.phone_no,
            "date_of_birth": profile.date_of_birth,
            "gender": profile.gender,
            "address": profile.address,
        },
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE MY PROFILE
# PATCH /api/dashboards/candidate/my-profile/
# ============================================================
@api_view(["PATCH"])
# @permission_classes([IsAuthenticated])   # ← production mein uncomment karo
def candidate_my_profile_update(request):

    user = request.user

    # Auth check
    if not user or not user.is_authenticated:
        return Response({
            "success": False,
            "message": "Authentication required.",
            "data": None,
        }, status=status.HTTP_401_UNAUTHORIZED)

    if user.role != "candidate":
        return Response({
            "success": False,
            "message": "Candidate access required.",
            "data": None,
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        profile = CandidateProfile.objects.get(user=user)
    except CandidateProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "Candidate profile not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    data = request.data

    # ---------- User fields ----------
    if "full_name" in data:
        if not data["full_name"] or not str(data["full_name"]).strip():
            return Response({
                "success": False,
                "message": "full_name cannot be empty.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)
        user.full_name = data["full_name"].strip()

    if "email" in data:
        email = str(data["email"]).strip().lower()
        if not email:
            return Response({
                "success": False,
                "message": "email cannot be empty.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        # Duplicate email check (dusre user ne use kiya hai?)
        from apps.accounts.models import User
        if User.objects.filter(email__iexact=email).exclude(user_id=user.user_id).exists():
            return Response({
                "success": False,
                "message": "This email is already registered by another user.",
                "data": None,
            }, status=status.HTTP_409_CONFLICT)

        user.email = email

    if "phone_no" in data:
        user.phone_no = data["phone_no"] or None

    # ---------- Candidate Profile fields ----------
    if "date_of_birth" in data:
        profile.date_of_birth = data["date_of_birth"] or None

    if "gender" in data:
        gender = data["gender"]
        valid_genders = [c[0] for c in CandidateProfile.GENDER_CHOICES]

        if gender and gender not in valid_genders:
            return Response({
                "success": False,
                "message": f"Invalid gender. Allowed: {valid_genders}",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        profile.gender = gender or None

    if "address" in data:
        profile.address = data["address"] or None

    user.save()
    profile.save()

    return Response({
        "success": True,
        "message": "Candidate profile updated successfully.",
        "data": {
            "candidate_id": profile.candidate_id,
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "phone_no": user.phone_no,
            "date_of_birth": profile.date_of_birth,
            "gender": profile.gender,
            "address": profile.address,
        },
    }, status=status.HTTP_200_OK)
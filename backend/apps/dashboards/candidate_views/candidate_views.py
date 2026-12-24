
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import CandidateProfile, User


# ============================================================
# HELPER: PROFILE RESPONSE DATA
# ============================================================
def get_candidate_profile_data(profile):
    user = profile.user

    return {
        "candidate_id": profile.candidate_id,
        "user_id": user.user_id,
        "full_name": user.full_name,
        "email": user.email,
        "phone_no": user.phone_no,
        "date_of_birth": profile.date_of_birth,
        "gender": profile.gender,
        "address": profile.address,
        "profile_picture": (
            profile.profile_picture.url
            if profile.profile_picture
            else None
        ),
    }


# ============================================================
# GET MY PROFILE
# GET /api/dashboards/candidate/my-profile/
# ============================================================
@api_view(["GET"])
def candidate_my_profile(request):

    user = request.user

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
        profile = CandidateProfile.objects.select_related(
            "user"
        ).get(user=user)

    except CandidateProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "Candidate profile not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    return Response({
        "success": True,
        "message": "Candidate profile fetched successfully.",
        "data": get_candidate_profile_data(profile),
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE MY PROFILE
# PATCH /api/dashboards/candidate/my-profile/update/
# ============================================================
@api_view(["PATCH"])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def candidate_my_profile_update(request):

    user = request.user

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

    # --------------------------------------------------------
    # UPDATE USER FIELDS
    # --------------------------------------------------------

    if "full_name" in data:
        full_name = str(data["full_name"]).strip()

        if not full_name:
            return Response({
                "success": False,
                "message": "full_name cannot be empty.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        user.full_name = full_name

    if "email" in data:
        email = str(data["email"]).strip().lower()

        if not email:
            return Response({
                "success": False,
                "message": "email cannot be empty.",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(
            email__iexact=email
        ).exclude(user_id=user.user_id).exists():

            return Response({
                "success": False,
                "message": "This email is already registered by another user.",
                "data": None,
            }, status=status.HTTP_409_CONFLICT)

        user.email = email

    if "phone_no" in data:
        user.phone_no = data["phone_no"] or None

    # --------------------------------------------------------
    # UPDATE CANDIDATE PROFILE FIELDS
    # --------------------------------------------------------

    if "date_of_birth" in data:
        profile.date_of_birth = data["date_of_birth"] or None

    if "gender" in data:
        gender = data["gender"]

        valid_genders = [
            choice[0]
            for choice in CandidateProfile.GENDER_CHOICES
        ]

        if gender and gender not in valid_genders:
            return Response({
                "success": False,
                "message": f"Invalid gender. Allowed: {valid_genders}",
                "data": None,
            }, status=status.HTTP_400_BAD_REQUEST)

        profile.gender = gender or None

    if "address" in data:
        profile.address = data["address"] or None

    # --------------------------------------------------------
    # PROFILE PICTURE - FIRST TIME UPLOAD ONLY
    # --------------------------------------------------------

    if "profile_picture" in request.FILES:

        # Prevent candidate from replacing an existing picture
        if profile.profile_picture:
            return Response({
                "success": False,
                "message": (
                    "Profile picture has already been uploaded. "
                    "You cannot change or replace it."
                ),
                "data": None,
            }, status=status.HTTP_403_FORBIDDEN)

        # Allow first-time upload
        profile.profile_picture = request.FILES["profile_picture"]

    # --------------------------------------------------------
    # SAVE CHANGES
    # --------------------------------------------------------

    user.save()
    profile.save()

    return Response({
        "success": True,
        "message": "Candidate profile updated successfully.",
        "data": get_candidate_profile_data(profile),
    }, status=status.HTTP_200_OK)

# from rest_framework.decorators import api_view, parser_classes
# from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
# from rest_framework.response import Response
# from rest_framework import status

# from apps.accounts.models import CandidateProfile, User


# # ============================================================
# # HELPER: PROFILE RESPONSE DATA
# # ============================================================
# def get_candidate_profile_data(profile):
#     user = profile.user

#     return {
#         "candidate_id": profile.candidate_id,
#         "user_id": user.user_id,
#         "full_name": user.full_name,
#         "email": user.email,
#         "phone_no": user.phone_no,
#         "date_of_birth": profile.date_of_birth,
#         "gender": profile.gender,
#         "address": profile.address,
#         "profile_picture": (
#             profile.profile_picture.url
#             if profile.profile_picture
#             else None
#         ),
#     }


# # ============================================================
# # GET MY PROFILE
# # GET /api/dashboards/candidate/my-profile/
# # ============================================================
# @api_view(["GET"])
# def candidate_my_profile(request):

#     user = request.user

#     if not user or not user.is_authenticated:
#         return Response({
#             "success": False,
#             "message": "Authentication required.",
#             "data": None,
#         }, status=status.HTTP_401_UNAUTHORIZED)

#     if user.role != "candidate":
#         return Response({
#             "success": False,
#             "message": "Candidate access required.",
#             "data": None,
#         }, status=status.HTTP_403_FORBIDDEN)

#     try:
#         profile = CandidateProfile.objects.select_related(
#             "user"
#         ).get(user=user)

#     except CandidateProfile.DoesNotExist:
#         return Response({
#             "success": False,
#             "message": "Candidate profile not found.",
#             "data": None,
#         }, status=status.HTTP_404_NOT_FOUND)

#     return Response({
#         "success": True,
#         "message": "Candidate profile fetched successfully.",
#         "data": get_candidate_profile_data(profile),
#     }, status=status.HTTP_200_OK)


# # ============================================================
# # UPDATE MY PROFILE
# # PATCH /api/dashboards/candidate/my-profile/update/
# # ============================================================
# @api_view(["PATCH"])
# @parser_classes([MultiPartParser, FormParser, JSONParser])
# def candidate_my_profile_update(request):

#     user = request.user

#     if not user or not user.is_authenticated:
#         return Response({
#             "success": False,
#             "message": "Authentication required.",
#             "data": None,
#         }, status=status.HTTP_401_UNAUTHORIZED)

#     if user.role != "candidate":
#         return Response({
#             "success": False,
#             "message": "Candidate access required.",
#             "data": None,
#         }, status=status.HTTP_403_FORBIDDEN)

#     try:
#         profile = CandidateProfile.objects.get(user=user)

#     except CandidateProfile.DoesNotExist:
#         return Response({
#             "success": False,
#             "message": "Candidate profile not found.",
#             "data": None,
#         }, status=status.HTTP_404_NOT_FOUND)

#     data = request.data

#     # --------------------------------------------------------
#     # UPDATE USER FIELDS
#     # --------------------------------------------------------

#     if "full_name" in data:
#         full_name = str(data["full_name"]).strip()

#         if not full_name:
#             return Response({
#                 "success": False,
#                 "message": "full_name cannot be empty.",
#                 "data": None,
#             }, status=status.HTTP_400_BAD_REQUEST)

#         user.full_name = full_name

#     if "email" in data:
#         email = str(data["email"]).strip().lower()

#         if not email:
#             return Response({
#                 "success": False,
#                 "message": "email cannot be empty.",
#                 "data": None,
#             }, status=status.HTTP_400_BAD_REQUEST)

#         if User.objects.filter(
#             email__iexact=email
#         ).exclude(user_id=user.user_id).exists():

#             return Response({
#                 "success": False,
#                 "message": "This email is already registered by another user.",
#                 "data": None,
#             }, status=status.HTTP_409_CONFLICT)

#         user.email = email

#     if "phone_no" in data:
#         user.phone_no = data["phone_no"] or None

#     # --------------------------------------------------------
#     # UPDATE CANDIDATE PROFILE FIELDS
#     # --------------------------------------------------------

#     if "date_of_birth" in data:
#         profile.date_of_birth = data["date_of_birth"] or None

#     if "gender" in data:
#         gender = data["gender"]

#         valid_genders = [
#             choice[0]
#             for choice in CandidateProfile.GENDER_CHOICES
#         ]

#         if gender and gender not in valid_genders:
#             return Response({
#                 "success": False,
#                 "message": f"Invalid gender. Allowed: {valid_genders}",
#                 "data": None,
#             }, status=status.HTTP_400_BAD_REQUEST)

#         profile.gender = gender or None

#     if "address" in data:
#         profile.address = data["address"] or None

#     # --------------------------------------------------------
#     # UPDATE PROFILE PICTURE
#     # --------------------------------------------------------

#     if "profile_picture" in request.FILES:
#         profile.profile_picture = request.FILES["profile_picture"]

#     # --------------------------------------------------------
#     # SAVE CHANGES
#     # --------------------------------------------------------

#     user.save()
#     profile.save()

#     return Response({
#         "success": True,
#         "message": "Candidate profile updated successfully.",
#         "data": get_candidate_profile_data(profile),
#     }, status=status.HTTP_200_OK)

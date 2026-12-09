
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from utils.validators import parse_json
from apps.accounts.models import CandidateProfile
from utils.response import success_response, error_response
from utils.decorators import jwt_required_json


# ============================================================
# GET MY PROFILE
# GET /api/dashboards/candidate/my-profile/
# ============================================================

@jwt_required_json
@require_http_methods(["GET"])
def candidate_my_profile(request):

    user = request.user

    if user.role != "candidate":
        return error_response(
            "Candidate access required.",
            status=403,
        )

    try:
        profile = CandidateProfile.objects.select_related("user").get(
            user=user
        )

    except CandidateProfile.DoesNotExist:
        return error_response(
            "Candidate profile not found.",
            status=404,
        )

    return success_response(
        {
            "candidate_id": profile.candidate_id,
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "phone_no": user.phone_no,
            "date_of_birth": profile.date_of_birth,
            "gender": profile.gender,
            "address": profile.address,
        },
        message="Candidate profile fetched successfully.",
    )


# ============================================================
# UPDATE MY PROFILE
# PATCH /api/dashboards/candidate/my-profile/
# ============================================================

@csrf_exempt
@jwt_required_json
@require_http_methods(["PATCH"])
def candidate_my_profile_update(request):

    user = request.user

    if user.role != "candidate":
        return error_response(
            "Candidate access required.",
            status=403,
        )

    try:
        profile = CandidateProfile.objects.get(user=user)

    except CandidateProfile.DoesNotExist:
        return error_response(
            "Candidate profile not found.",
            status=404,
        )

    data, err = parse_json(request)

    if err:
        return error_response(err, status=400)

    # User fields
    if "full_name" in data:
        user.full_name = data["full_name"]

    if "email" in data:
        user.email = data["email"]

    if "phone_no" in data:
        user.phone_no = data["phone_no"]

    # Candidate Profile fields
    if "date_of_birth" in data:
        profile.date_of_birth = data["date_of_birth"]

    if "gender" in data:

        gender = data["gender"]

        valid_genders = [
            choice[0]
            for choice in CandidateProfile.GENDER_CHOICES
        ]

        if gender and gender not in valid_genders:
            return error_response(
                f"Invalid gender. Allowed: {valid_genders}",
                status=400,
            )

        profile.gender = gender

    if "address" in data:
        profile.address = data["address"]

    user.save()
    profile.save()

    return success_response(
        {
            "candidate_id": profile.candidate_id,
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "phone_no": user.phone_no,
            "date_of_birth": profile.date_of_birth,
            "gender": profile.gender,
            "address": profile.address,
        },
        message="Candidate profile updated successfully.",
    )

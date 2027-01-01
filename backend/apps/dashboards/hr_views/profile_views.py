
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import HRProfile


# ============================================================
# GET LOGGED-IN HR PROFILE
# GET /api/dashboards/hr/my-profile/
# ============================================================
 
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def hr_my_profile(request):

    if request.user.role != "hr":
        return Response({
            "success": False,
            "message": "HR account required.",
            "data": None
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        profile = HRProfile.objects.select_related("user").get(
            user=request.user
        )

    except HRProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "HR profile not found.",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    user = profile.user

    return Response({
        "success": True,
        "message": "HR profile fetched successfully.",
        "data": {
            "hr_id": profile.hr_id,
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "phone_no": user.phone_no,
            "role": user.role,
            "department": profile.department,
            "designation": profile.designation,
            "created_at": profile.created_at
        }
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE LOGGED-IN HR PROFILE
# PATCH /api/dashboards/hr/my-profile/update/
# ============================================================

@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def hr_my_profile_update(request):

    if request.user.role != "hr":
        return Response({
            "success": False,
            "message": "HR account required.",
            "data": None
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        profile = HRProfile.objects.select_related("user").get(
            user=request.user
        )

    except HRProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "HR profile not found.",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    user = profile.user

    allowed_fields = {
        "full_name",
        "phone_no",
        "department",
        "designation"
    }

    invalid_fields = set(request.data.keys()) - allowed_fields

    if invalid_fields:
        return Response({
            "success": False,
            "message": "Some fields cannot be updated.",
            "invalid_fields": list(invalid_fields),
            "data": None
        }, status=status.HTTP_400_BAD_REQUEST)

    # Update User fields
    if "full_name" in request.data:
        user.full_name = request.data["full_name"]

    if "phone_no" in request.data:
        user.phone_no = request.data["phone_no"]

    # Update HRProfile fields
    if "department" in request.data:
        profile.department = request.data["department"]

    if "designation" in request.data:
        profile.designation = request.data["designation"]

    user.save()
    profile.save()

    return Response({
        "success": True,
        "message": "HR profile updated successfully.",
        "data": {
            "hr_id": profile.hr_id,
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "phone_no": user.phone_no,
            "role": user.role,
            "department": profile.department,
            "designation": profile.designation,
            "created_at": profile.created_at
        }
    }, status=status.HTTP_200_OK)

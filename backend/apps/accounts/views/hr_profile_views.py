
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import User, HRProfile
from apps.accounts.serializers.hr_profile_serializers import HRProfileSerializer


# ============================================================
# CREATE HR PROFILE
# POST /api/hr-profiles/create/
# ============================================================
@api_view(["POST"])
def hr_profile_create(request):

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

    if user.role != "hr":
        return Response({
            "success": False,
            "message": f"User role must be 'hr' to create HR profile (current: {user.role})",
            "data": None
        }, status=status.HTTP_400_BAD_REQUEST)

    if HRProfile.objects.filter(user=user).exists():
        return Response({
            "success": False,
            "message": "HR profile already exists for this user",
            "data": None
        }, status=status.HTTP_409_CONFLICT)

    serializer = HRProfileSerializer(data={
        "user": user.user_id,
        "department": request.data.get("department"),
        "designation": request.data.get("designation")
    })

    if serializer.is_valid():
        profile = serializer.save()

        return Response({
            "success": True,
            "message": "HR profile created",
            "data": {
                "hr_id": profile.hr_id,
                "user_id": profile.user.user_id,
                "department": profile.department,
                "designation": profile.designation
            }
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# LIST HR PROFILES
# GET /api/hr-profiles/
# ============================================================
@api_view(["GET"])
def hr_profile_list(request):

    profiles = HRProfile.objects.all()

    serializer = HRProfileSerializer(profiles, many=True)

    return Response({
        "success": True,
        "message": "HR profiles fetched",
        "data": serializer.data
    }, status=status.HTTP_200_OK)


# ============================================================
# GET ONE HR PROFILE
# GET /api/hr-profiles/<hr_id>/
# ============================================================
@api_view(["GET"])
def hr_profile_detail(request, hr_id):

    try:
        profile = HRProfile.objects.select_related("user").get(pk=hr_id)

    except HRProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "HR profile not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    return Response({
        "success": True,
        "message": "HR profile fetched",
        "data": {
            "hr_id": profile.hr_id,
            "user_id": profile.user.user_id,
            "full_name": profile.user.full_name,
            "email": profile.user.email,
            "department": profile.department,
            "designation": profile.designation,
            "created_at": profile.created_at
        }
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE HR PROFILE
# PUT /api/hr-profiles/<hr_id>/update/
# ============================================================
@api_view(["PUT", "PATCH"])
def hr_profile_update(request, hr_id):

    try:
        profile = HRProfile.objects.get(pk=hr_id)

    except HRProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "HR profile not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = HRProfileSerializer(
        profile,
        data=request.data,
        partial=(request.method == "PATCH")
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "HR profile updated",
            "data": {
                "hr_id": profile.hr_id
            }
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# DELETE HR PROFILE
# DELETE /api/hr-profiles/<hr_id>/delete/
# ============================================================
@api_view(["DELETE"])
def hr_profile_delete(request, hr_id):

    try:
        profile = HRProfile.objects.get(pk=hr_id)

    except HRProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "HR profile not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    profile.delete()

    return Response({
        "success": True,
        "message": "HR profile deleted",
        "data": None
    }, status=status.HTTP_200_OK)

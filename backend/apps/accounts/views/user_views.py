
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import User
from apps.accounts.serializers.user_serializers import UserSerializer


# ============================================================
# LIST ALL USERS
# GET /api/users/
# ============================================================
@api_view(["GET"])
def user_list(request):
    users = User.objects.all()
    serializer = UserSerializer(users, many=True)

    return Response({
        "success": True,
        "message": "Users fetched",
        "data": serializer.data
    }, status=status.HTTP_200_OK)


# ============================================================
# GET ONE USER
# GET /api/users/<user_id>/
# ============================================================
@api_view(["GET"])
def user_detail(request, user_id):
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return Response({
            "success": False,
            "message": "User not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = UserSerializer(user)

    return Response({
        "success": True,
        "message": "User fetched",
        "data": serializer.data
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE USER
# PUT / PATCH /api/users/<user_id>/
# ============================================================
@api_view(["PUT", "PATCH"])
def user_update(request, user_id):
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return Response({
            "success": False,
            "message": "User not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = UserSerializer(
        user,
        data=request.data,
        partial=(request.method == "PATCH")
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "User updated",
            "data": {"user_id": user.user_id}
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# DELETE USER
# DELETE /api/users/<user_id>/
# ============================================================
@api_view(["DELETE"])
def user_delete(request, user_id):
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return Response({
            "success": False,
            "message": "User not found",
            "data": None
        }, status=status.HTTP_404_NOT_FOUND)

    user.delete()

    return Response({
        "success": True,
        "message": "User deleted",
        "data": None
    }, status=status.HTTP_200_OK)


from django.contrib.auth import authenticate
from django.conf import settings

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from apps.accounts.models import CandidateProfile, HRProfile
from apps.accounts.serializers.auth_serializers import RegisterSerializer


# ============================================================
# HELPER — Role-specific ID payload
# ============================================================

def build_user_payload(user):
    data = {
        "user_id": user.user_id,
        "full_name": user.full_name,
        "email": user.email,
        "phone_no": user.phone_no,
        "role": user.role,
    }

    if user.role == "candidate":
        profile, _ = CandidateProfile.objects.get_or_create(user=user)
        data["candidate_id"] = profile.candidate_id

    elif user.role == "hr":
        profile, _ = HRProfile.objects.get_or_create(user=user)
        data["hr_id"] = profile.hr_id

    return data


# ============================================================
# REGISTER
# POST /api/auth/register/
# ============================================================

@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):

    serializer = RegisterSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "data": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = serializer.save()

    return Response(
        {
            "success": True,
            "message": "Registration successful",
            "data": {
                "user_id": user.user_id,
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role,
            },
        },
        status=status.HTTP_201_CREATED,
    )


# ============================================================
# LOGIN
# POST /api/auth/login/
# Access Token: JSON response
# Refresh Token: HttpOnly cookie
# ============================================================

@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):

    email = request.data.get("email")
    password = request.data.get("password")

    if not email or not password:
        return Response(
            {
                "success": False,
                "message": "Email and password are required",
                "data": None,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = authenticate(
        request,
        username=email,
        password=password,
    )

    if user is None:
        return Response(
            {
                "success": False,
                "message": "Invalid email or password",
                "data": None,
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.is_active:
        return Response(
            {
                "success": False,
                "message": "Account is inactive",
                "data": None,
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    refresh = RefreshToken.for_user(user)
    access = refresh.access_token

    response = Response(
        {
            "success": True,
            "message": "Login successful",
            "data": {
                "user": build_user_payload(user),
                "access": str(access),
            },
        },
        status=status.HTTP_200_OK,
    )

    response.set_cookie(
        key="refresh_token",
        value=str(refresh),
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Lax",
        max_age=7 * 24 * 60 * 60,
        path="/api/auth/",
    )

    return response


# ============================================================
# LOGOUT
# POST /api/auth/logout/
# ============================================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):

    refresh_token = request.COOKIES.get("refresh_token")

    if not refresh_token:
        return Response(
            {
                "success": False,
                "message": "Refresh token not found",
                "data": None,
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        token = RefreshToken(refresh_token)
        token.blacklist()

        response = Response(
            {
                "success": True,
                "message": "Logout successful",
                "data": {},
            },
            status=status.HTTP_200_OK,
        )

        response.delete_cookie(
            key="refresh_token",
            path="/api/auth/",
            samesite="Lax",
        )

        return response

    except TokenError:
        return Response(
            {
                "success": False,
                "message": "Invalid or expired refresh token",
                "data": None,
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )


# ============================================================
# ME
# GET /api/auth/me/
# ============================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):

    user = request.user

    payload = build_user_payload(user)
    payload["is_active"] = user.is_active
    payload["created_at"] = user.created_at

    return Response(
        {
            "success": True,
            "message": "Current user",
            "data": payload,
        },
        status=status.HTTP_200_OK,
    )

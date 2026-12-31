
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.notifications.models import Notification


def candidate_access(request):
    """
    Allow only authenticated candidate accounts.
    """
    if getattr(request.user, "role", None) != "candidate":
        return Response({
            "success": False,
            "message": "Candidate account required.",
            "data": None,
        }, status=status.HTTP_403_FORBIDDEN)

    return None


def serialize_notification(notification):
    return {
        "notification_id": notification.notification_id,
        "title": notification.title,
        "message": notification.message,
        "notification_type": notification.notification_type,
        "is_read": notification.is_read,
        "related_url": notification.related_url,
        "created_at": notification.created_at,
    }


# ---------- 1. LIST ALL NOTIFICATIONS ----------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_notifications_list(request):

    access_error = candidate_access(request)
    if access_error:
        return access_error

    notifications = Notification.objects.filter(
        user=request.user
    ).order_by("-created_at")

    data = [
        serialize_notification(notification)
        for notification in notifications
    ]

    return Response({
        "success": True,
        "message": "Notifications retrieved successfully.",
        "total": len(data),
        "data": data,
    }, status=status.HTTP_200_OK)


# ---------- 2. GET SINGLE NOTIFICATION ----------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_notification_detail(request, notification_id):

    access_error = candidate_access(request)
    if access_error:
        return access_error

    try:
        notification = Notification.objects.get(
            notification_id=notification_id,
            user=request.user,
        )
    except Notification.DoesNotExist:
        return Response({
            "success": False,
            "message": "Notification not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    return Response({
        "success": True,
        "message": "Notification retrieved successfully.",
        "data": serialize_notification(notification),
    }, status=status.HTTP_200_OK)


# ---------- 3. UPDATE NOTIFICATION (READ / UNREAD) ----------
@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def candidate_notification_update(request, notification_id):

    access_error = candidate_access(request)
    if access_error:
        return access_error

    try:
        notification = Notification.objects.get(
            notification_id=notification_id,
            user=request.user,
        )
    except Notification.DoesNotExist:
        return Response({
            "success": False,
            "message": "Notification not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    if "is_read" not in request.data:
        return Response({
            "success": False,
            "message": "is_read field is required.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    is_read = request.data["is_read"]

    if not isinstance(is_read, bool):
        return Response({
            "success": False,
            "message": "is_read must be true or false.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    notification.is_read = is_read
    notification.save(update_fields=["is_read"])

    return Response({
        "success": True,
        "message": "Notification updated successfully.",
        "data": serialize_notification(notification),
    }, status=status.HTTP_200_OK)


# ---------- 4. DELETE SINGLE NOTIFICATION ----------
@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def candidate_notification_delete(request, notification_id):

    access_error = candidate_access(request)
    if access_error:
        return access_error

    try:
        notification = Notification.objects.get(
            notification_id=notification_id,
            user=request.user,
        )
    except Notification.DoesNotExist:
        return Response({
            "success": False,
            "message": "Notification not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    notification.delete()

    return Response({
        "success": True,
        "message": "Notification deleted successfully.",
        "data": None,
    }, status=status.HTTP_200_OK)


# ---------- 5. GET UNREAD NOTIFICATIONS COUNT ----------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def candidate_unread_notifications_count(request):

    access_error = candidate_access(request)
    if access_error:
        return access_error

    unread_count = Notification.objects.filter(
        user=request.user,
        is_read=False,
    ).count()

    return Response({
        "success": True,
        "message": "Unread notification count retrieved.",
        "data": {
            "unread_count": unread_count,
        },
    }, status=status.HTTP_200_OK)


# ---------- 6. MARK ALL NOTIFICATIONS AS READ ----------
@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def candidate_notifications_read_all(request):

    access_error = candidate_access(request)
    if access_error:
        return access_error

    updated_count = Notification.objects.filter(
        user=request.user,
        is_read=False,
    ).update(is_read=True)

    return Response({
        "success": True,
        "message": "All notifications marked as read.",
        "data": {
            "updated_count": updated_count,
        },
    }, status=status.HTTP_200_OK)

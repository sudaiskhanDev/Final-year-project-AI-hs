
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .models import Notification
from .serializers import NotificationSerializer


# =====================================================
# CREATE AND LIST NOTIFICATIONS
# GET  /api/notifications/
# POST /api/notifications/
# =====================================================

@api_view(["GET", "POST"])
def notification_list_create(request):

    # GET - List All Notifications

    if request.method == "GET":

        notifications = Notification.objects.all().order_by("-created_at")

        serializer = NotificationSerializer(
            notifications,
            many=True
        )

        return Response({
            "success": True,
            "message": "Notifications retrieved successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    # POST - Create Notification

    elif request.method == "POST":

        serializer = NotificationSerializer(data=request.data)

        if serializer.is_valid():

            serializer.save()

            return Response({
                "success": True,
                "message": "Notification created successfully.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "message": "Invalid notification data.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


# =====================================================
# RETRIEVE, UPDATE AND DELETE NOTIFICATION
# GET    /api/notifications/<notification_id>/
# PUT    /api/notifications/<notification_id>/
# PATCH  /api/notifications/<notification_id>/
# DELETE /api/notifications/<notification_id>/
# =====================================================

@api_view(["GET", "PUT", "PATCH", "DELETE"])
def notification_detail(request, notification_id):

    try:

        notification = Notification.objects.get(
            notification_id=notification_id
        )

    except Notification.DoesNotExist:

        return Response({
            "success": False,
            "message": "Notification not found."
        }, status=status.HTTP_404_NOT_FOUND)

    # GET - Retrieve Notification

    if request.method == "GET":

        serializer = NotificationSerializer(notification)

        return Response({
            "success": True,
            "message": "Notification retrieved successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    # PUT - Full Update

    elif request.method == "PUT":

        serializer = NotificationSerializer(
            notification,
            data=request.data
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                "success": True,
                "message": "Notification updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "message": "Invalid notification data.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    # PATCH - Partial Update

    elif request.method == "PATCH":

        serializer = NotificationSerializer(
            notification,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                "success": True,
                "message": "Notification partially updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "message": "Invalid notification data.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    # DELETE - Delete Notification

    elif request.method == "DELETE":

        notification.delete()

        return Response({
            "success": True,
            "message": "Notification deleted successfully."
        }, status=status.HTTP_200_OK)


# =====================================================
# UNREAD NOTIFICATIONS COUNT
# GET /api/notifications/unread-count/
# =====================================================

@api_view(["GET"])
def unread_notification_count(request):

    count = Notification.objects.filter(
        is_read=False
    ).count()

    return Response({
        "success": True,
        "unread_count": count
    }, status=status.HTTP_200_OK)


# =====================================================
# MARK ALL NOTIFICATIONS AS READ
# PATCH /api/notifications/read-all/
# =====================================================

@api_view(["PATCH"])
def mark_all_notifications_read(request):

    Notification.objects.filter(
        is_read=False
    ).update(is_read=True)

    return Response({
        "success": True,
        "message": "All notifications marked as read."
    }, status=status.HTTP_200_OK)


from django.urls import path

from .views import (
    notification_list_create,
    notification_detail,
    unread_notification_count,
    mark_all_notifications_read,
)


urlpatterns = [

    # List and Create Notifications
    path(
        "",
        notification_list_create,
        name="notification-list-create"
    ),

    # Unread Notifications Count
    path(
        "unread-count/",
        unread_notification_count,
        name="unread-notification-count"
    ),

    # Mark All Notifications as Read
    path(
        "read-all/",
        mark_all_notifications_read,
        name="mark-all-notifications-read"
    ),

    # Retrieve, Update and Delete Notification
    path(
        "<int:notification_id>/",
        notification_detail,
        name="notification-detail"
    ),

]

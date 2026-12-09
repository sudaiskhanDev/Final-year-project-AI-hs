from django.urls import path

from .views.candidate_views import (
    candidate_my_profile,
    candidate_my_profile_update,
)

urlpatterns = [
    path(
        "candidate/my-profile/",
        candidate_my_profile,
        name="candidate-my-profile",
    ),
    path(
        "candidate/my-profile/",
        candidate_my_profile_update,
        name="candidate-my-profile-update",
    ),
]
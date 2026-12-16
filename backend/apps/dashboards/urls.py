
from django.urls import path

from .candidate_views.candidate_views import (
    candidate_my_profile,
    candidate_my_profile_update,
)

from .candidate_views.resume_views import (
    candidate_my_resumes,
    candidate_upload_resume,
    candidate_resume_detail,
    candidate_update_resume,
    candidate_delete_resume,
)


urlpatterns = [

    # Candidate Profile APIs
    path(
        "candidate/my-profile/",
        candidate_my_profile,
        name="candidate-my-profile",
    ),

    path(
        "candidate/my-profile/update/",
        candidate_my_profile_update,
        name="candidate-my-profile-update",
    ),

    # Candidate Resume Management APIs
    path(
        "candidate/my-resumes/",
        candidate_my_resumes,
        name="candidate-my-resumes",
    ),

    path(
        "candidate/my-resumes/upload/",
        candidate_upload_resume,
        name="candidate-upload-resume",
    ),

    path(
        "candidate/my-resumes/<int:resume_id>/",
        candidate_resume_detail,
        name="candidate-resume-detail",
    ),

    path(
        "candidate/my-resumes/<int:resume_id>/update/",
        candidate_update_resume,
        name="candidate-update-resume",
    ),

    path(
        "candidate/my-resumes/<int:resume_id>/delete/",
        candidate_delete_resume,
        name="candidate-delete-resume",
    ),

]

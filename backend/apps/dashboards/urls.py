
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

from .candidate_views.skills_views import (
    candidate_my_skills,
    candidate_add_skill,
    candidate_skill_detail,
    candidate_update_skill,
    candidate_delete_skill,
)


urlpatterns = [

    # ==========================================
    # Candidate Profile APIs
    # ==========================================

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


    # ==========================================
    # Candidate Resume Management APIs
    # ==========================================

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


    # ==========================================
    # Candidate Skills Management APIs
    # ==========================================

    path(
        "candidate/my-skills/",
        candidate_my_skills,
        name="candidate-my-skills",
    ),

    path(
        "candidate/my-skills/add/",
        candidate_add_skill,
        name="candidate-add-skill",
    ),

    path(
        "candidate/my-skills/<int:candidate_skill_id>/",
        candidate_skill_detail,
        name="candidate-skill-detail",
    ),

    path(
        "candidate/my-skills/<int:candidate_skill_id>/update/",
        candidate_update_skill,
        name="candidate-update-skill",
    ),

    path(
        "candidate/my-skills/<int:candidate_skill_id>/delete/",
        candidate_delete_skill,
        name="candidate-delete-skill",
    ),

]


from django.urls import path
from apps.dashboards.candidate_views import notifications_views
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

from .candidate_views.experience_views import (
    candidate_my_experiences,
    candidate_add_experience,
    candidate_experience_detail,
    candidate_update_experience,
    candidate_delete_experience,
)

from .candidate_views.languages_views import (
    candidate_my_languages,
    candidate_add_language,
    candidate_language_detail,
    candidate_update_language,
    candidate_delete_language,
)

from .candidate_views.qualifications_views import (
    candidate_my_qualifications,
    candidate_add_qualification,
    candidate_qualification_detail,
    candidate_update_qualification,
    candidate_delete_qualification,
)

from .candidate_views.applications_views import (
    candidate_create_application,
    candidate_my_applications,
    candidate_application_detail,
    candidate_update_application,
    candidate_delete_application,
)

# Candidate CV Processing
from .candidate_views.cv_processing_views import (
    process_candidate_cv_view,
    confirm_candidate_cv_view,
)

from .hr_views.profile_views import (
    hr_my_profile,
    hr_my_profile_update,
)




from .hr_views.masterdata_views import (
    hr_skills_list_create,
    hr_skill_detail,
    hr_qualifications_list_create,
    hr_qualification_detail,
    hr_languages_list_create,
    hr_language_detail,
    hr_job_categories_list_create,
    hr_job_category_detail,
    hr_job_subcategories_list_create,
    hr_job_subcategory_detail,
)

from .hr_views.jobs_views import (
    hr_jobs_list_create,
    hr_job_detail,
)

from .hr_views.applications_views import (
    hr_applications_list,
    hr_application_detail,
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
    # Candidate CV Processing APIs
    # ==========================================

    # Step 2: Match CV with JobNest master records
    path(
        "candidate/cv-processing/",
        process_candidate_cv_view,
        name="candidate-cv-processing",
    ),

    # Step 3: Confirm and save candidate-approved data
    path(
        "candidate/cv-processing/confirm/",
        confirm_candidate_cv_view,
        name="candidate-cv-processing-confirm",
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

    # ==========================================
    # Candidate Experience Management APIs
    # ==========================================

    path(
        "candidate/my-experiences/",
        candidate_my_experiences,
        name="candidate-my-experiences",
    ),

    path(
        "candidate/my-experiences/add/",
        candidate_add_experience,
        name="candidate-add-experience",
    ),

    path(
        "candidate/my-experiences/<int:exp_id>/",
        candidate_experience_detail,
        name="candidate-experience-detail",
    ),

    path(
        "candidate/my-experiences/<int:exp_id>/update/",
        candidate_update_experience,
        name="candidate-update-experience",
    ),

    path(
        "candidate/my-experiences/<int:exp_id>/delete/",
        candidate_delete_experience,
        name="candidate-delete-experience",
    ),

    # ==========================================
    # Candidate Languages Management APIs
    # ==========================================

    path(
        "candidate/my-languages/",
        candidate_my_languages,
        name="candidate-my-languages",
    ),

    path(
        "candidate/my-languages/add/",
        candidate_add_language,
        name="candidate-add-language",
    ),

    path(
        "candidate/my-languages/<int:cand_lang_id>/",
        candidate_language_detail,
        name="candidate-language-detail",
    ),

    path(
        "candidate/my-languages/<int:cand_lang_id>/update/",
        candidate_update_language,
        name="candidate-update-language",
    ),

    path(
        "candidate/my-languages/<int:cand_lang_id>/delete/",
        candidate_delete_language,
        name="candidate-delete-language",
    ),

    # ==========================================
    # Candidate Qualifications Management APIs
    # ==========================================

    path(
        "candidate/my-qualifications/",
        candidate_my_qualifications,
        name="candidate-my-qualifications",
    ),

    path(
        "candidate/my-qualifications/add/",
        candidate_add_qualification,
        name="candidate-add-qualification",
    ),

    path(
        "candidate/my-qualifications/<int:cq_id>/",
        candidate_qualification_detail,
        name="candidate-qualification-detail",
    ),

    path(
        "candidate/my-qualifications/<int:cq_id>/update/",
        candidate_update_qualification,
        name="candidate-update-qualification",
    ),

    path(
        "candidate/my-qualifications/<int:cq_id>/delete/",
        candidate_delete_qualification,
        name="candidate-delete-qualification",
    ),

    # ==========================================
    # Candidate Applications CRUD APIs
    # ==========================================

    path(
        "candidate/my-applications/",
        candidate_my_applications,
        name="candidate-my-applications",
    ),

    path(
        "candidate/my-applications/create/",
        candidate_create_application,
        name="candidate-create-application",
    ),

    path(
        "candidate/my-applications/<int:application_id>/",
        candidate_application_detail,
        name="candidate-application-detail",
    ),

    path(
        "candidate/my-applications/<int:application_id>/update/",
        candidate_update_application,
        name="candidate-update-application",
    ),

    path(
        "candidate/my-applications/<int:application_id>/delete/",
        candidate_delete_application,
        name="candidate-delete-application",
    ),




# Candidate Notifications

path(
    "candidate/notifications/",
    notifications_views.candidate_notifications_list,
    name="candidate-notifications",
),

path(
    "candidate/notifications/unread-count/",
    notifications_views.candidate_unread_notifications_count,
    name="candidate-unread-notifications-count",
),

path(
    "candidate/notifications/read-all/",
    notifications_views.candidate_notifications_read_all,
    name="candidate-notifications-read-all",
),

path(
    "candidate/notifications/<int:notification_id>/",
    notifications_views.candidate_notification_detail,
    name="candidate-notification-detail",
),

path(
    "candidate/notifications/<int:notification_id>/update/",
    notifications_views.candidate_notification_update,
    name="candidate-notification-update",
),

path(
    "candidate/notifications/<int:notification_id>/delete/",
    notifications_views.candidate_notification_delete,
    name="candidate-notification-delete",
),





# ==========================================
# HR Profile APIs
# ==========================================

path(
    "hr/my-profile/",
    hr_my_profile,
    name="hr-my-profile",
),

path(
    "hr/my-profile/update/",
    hr_my_profile_update,
    name="hr-my-profile-update",
),


# ============================================================
# HR MASTER DATA
# ============================================================

path(
    "hr/masterdata/skills/",
    hr_skills_list_create,
    name="hr-skills-list-create",
),
path(
    "hr/masterdata/skills/<int:skill_id>/",
    hr_skill_detail,
    name="hr-skill-detail",
),

path(
    "hr/masterdata/qualifications/",
    hr_qualifications_list_create,
    name="hr-qualifications-list-create",
),
path(
    "hr/masterdata/qualifications/<int:qualification_id>/",
    hr_qualification_detail,
    name="hr-qualification-detail",
),

path(
    "hr/masterdata/languages/",
    hr_languages_list_create,
    name="hr-languages-list-create",
),
path(
    "hr/masterdata/languages/<int:lang_id>/",
    hr_language_detail,
    name="hr-language-detail",
),

path(
    "hr/masterdata/job-categories/",
    hr_job_categories_list_create,
    name="hr-job-categories-list-create",
),
path(
    "hr/masterdata/job-categories/<int:category_id>/",
    hr_job_category_detail,
    name="hr-job-category-detail",
),

path(
    "hr/masterdata/job-subcategories/",
    hr_job_subcategories_list_create,
    name="hr-job-subcategories-list-create",
),
path(
    "hr/masterdata/job-subcategories/<int:subcategory_id>/",
    hr_job_subcategory_detail,
    name="hr-job-subcategory-detail",
),
# ============================================================
# HR JOB MANAGEMENT APIs
# ============================================================

path(
    "hr/jobs/",
    hr_jobs_list_create,
    name="hr-jobs-list-create",
),

path(
    "hr/jobs/<int:job_id>/",
    hr_job_detail,
    name="hr-job-detail",
),

path(
    "hr/applications/",
    hr_applications_list,
    name="hr-applications-list",
),

path(
    "hr/applications/<int:application_id>/",
    hr_application_detail,
    name="hr-application-detail",
),
]

# from django.urls import path

# from .candidate_views.candidate_views import (
#     candidate_my_profile,
#     candidate_my_profile_update,
# )

# from .candidate_views.resume_views import (
#     candidate_my_resumes,
#     candidate_upload_resume,
#     candidate_resume_detail,
#     candidate_update_resume,
#     candidate_delete_resume,
# )

# from .candidate_views.skills_views import (
#     candidate_my_skills,
#     candidate_add_skill,
#     candidate_skill_detail,
#     candidate_update_skill,
#     candidate_delete_skill,
# )

# from .candidate_views.experience_views import (
#     candidate_my_experiences,
#     candidate_add_experience,
#     candidate_experience_detail,
#     candidate_update_experience,
#     candidate_delete_experience,
# )

# from .candidate_views.languages_views import (
#     candidate_my_languages,
#     candidate_add_language,
#     candidate_language_detail,
#     candidate_update_language,
#     candidate_delete_language,
# )

# from .candidate_views.qualifications_views import (
#     candidate_my_qualifications,
#     candidate_add_qualification,
#     candidate_qualification_detail,
#     candidate_update_qualification,
#     candidate_delete_qualification,
# )

# from .candidate_views.applications_views import (
#     candidate_create_application,
#     candidate_my_applications,
#     candidate_application_detail,
#     candidate_update_application,
#     candidate_delete_application,
# )

# # Candidate CV Processing
# from .candidate_views.cv_processing_views import (
#     process_candidate_cv_view,
# )


# urlpatterns = [

#     # ==========================================
#     # Candidate Profile APIs
#     # ==========================================

#     path(
#         "candidate/my-profile/",
#         candidate_my_profile,
#         name="candidate-my-profile",
#     ),

#     path(
#         "candidate/my-profile/update/",
#         candidate_my_profile_update,
#         name="candidate-my-profile-update",
#     ),

#     # ==========================================
#     # Candidate Resume Management APIs
#     # ==========================================

#     path(
#         "candidate/my-resumes/",
#         candidate_my_resumes,
#         name="candidate-my-resumes",
#     ),

#     path(
#         "candidate/my-resumes/upload/",
#         candidate_upload_resume,
#         name="candidate-upload-resume",
#     ),

#     path(
#         "candidate/my-resumes/<int:resume_id>/",
#         candidate_resume_detail,
#         name="candidate-resume-detail",
#     ),

#     path(
#         "candidate/my-resumes/<int:resume_id>/update/",
#         candidate_update_resume,
#         name="candidate-update-resume",
#     ),

#     path(
#         "candidate/my-resumes/<int:resume_id>/delete/",
#         candidate_delete_resume,
#         name="candidate-delete-resume",
#     ),

#     # ==========================================
#     # Candidate CV Processing API
#     # ==========================================

#     path(
#         "candidate/cv-processing/",
#         process_candidate_cv_view,
#         name="candidate-cv-processing",
#     ),

#     # ==========================================
#     # Candidate Skills Management APIs
#     # ==========================================

#     path(
#         "candidate/my-skills/",
#         candidate_my_skills,
#         name="candidate-my-skills",
#     ),

#     path(
#         "candidate/my-skills/add/",
#         candidate_add_skill,
#         name="candidate-add-skill",
#     ),

#     path(
#         "candidate/my-skills/<int:candidate_skill_id>/",
#         candidate_skill_detail,
#         name="candidate-skill-detail",
#     ),

#     path(
#         "candidate/my-skills/<int:candidate_skill_id>/update/",
#         candidate_update_skill,
#         name="candidate-update-skill",
#     ),

#     path(
#         "candidate/my-skills/<int:candidate_skill_id>/delete/",
#         candidate_delete_skill,
#         name="candidate-delete-skill",
#     ),

#     # ==========================================
#     # Candidate Experience Management APIs
#     # ==========================================

#     path(
#         "candidate/my-experiences/",
#         candidate_my_experiences,
#         name="candidate-my-experiences",
#     ),

#     path(
#         "candidate/my-experiences/add/",
#         candidate_add_experience,
#         name="candidate-add-experience",
#     ),

#     path(
#         "candidate/my-experiences/<int:exp_id>/",
#         candidate_experience_detail,
#         name="candidate-experience-detail",
#     ),

#     path(
#         "candidate/my-experiences/<int:exp_id>/update/",
#         candidate_update_experience,
#         name="candidate-update-experience",
#     ),

#     path(
#         "candidate/my-experiences/<int:exp_id>/delete/",
#         candidate_delete_experience,
#         name="candidate-delete-experience",
#     ),

#     # ==========================================
#     # Candidate Languages Management APIs
#     # ==========================================

#     path(
#         "candidate/my-languages/",
#         candidate_my_languages,
#         name="candidate-my-languages",
#     ),

#     path(
#         "candidate/my-languages/add/",
#         candidate_add_language,
#         name="candidate-add-language",
#     ),

#     path(
#         "candidate/my-languages/<int:cand_lang_id>/",
#         candidate_language_detail,
#         name="candidate-language-detail",
#     ),

#     path(
#         "candidate/my-languages/<int:cand_lang_id>/update/",
#         candidate_update_language,
#         name="candidate-update-language",
#     ),

#     path(
#         "candidate/my-languages/<int:cand_lang_id>/delete/",
#         candidate_delete_language,
#         name="candidate-delete-language",
#     ),

#     # ==========================================
#     # Candidate Qualifications Management APIs
#     # ==========================================

#     path(
#         "candidate/my-qualifications/",
#         candidate_my_qualifications,
#         name="candidate-my-qualifications",
#     ),

#     path(
#         "candidate/my-qualifications/add/",
#         candidate_add_qualification,
#         name="candidate-add-qualification",
#     ),

#     path(
#         "candidate/my-qualifications/<int:cq_id>/",
#         candidate_qualification_detail,
#         name="candidate-qualification-detail",
#     ),

#     path(
#         "candidate/my-qualifications/<int:cq_id>/update/",
#         candidate_update_qualification,
#         name="candidate-update-qualification",
#     ),

#     path(
#         "candidate/my-qualifications/<int:cq_id>/delete/",
#         candidate_delete_qualification,
#         name="candidate-delete-qualification",
#     ),

#     # ==========================================
#     # Candidate Applications CRUD APIs
#     # ==========================================

#     path(
#         "candidate/my-applications/",
#         candidate_my_applications,
#         name="candidate-my-applications",
#     ),

#     path(
#         "candidate/my-applications/create/",
#         candidate_create_application,
#         name="candidate-create-application",
#     ),

#     path(
#         "candidate/my-applications/<int:application_id>/",
#         candidate_application_detail,
#         name="candidate-application-detail",
#     ),

#     path(
#         "candidate/my-applications/<int:application_id>/update/",
#         candidate_update_application,
#         name="candidate-update-application",
#     ),

#     path(
#         "candidate/my-applications/<int:application_id>/delete/",
#         candidate_delete_application,
#         name="candidate-delete-application",
#     ),

# ]

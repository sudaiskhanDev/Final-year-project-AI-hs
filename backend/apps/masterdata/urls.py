
from django.urls import path

from .views import (
    # Skills
    skill_list_create,
    skill_detail,

    # Qualifications
    qualification_list_create,
    qualification_detail,

    # Languages
    language_list_create,
    language_detail,

    # Job Categories
    job_category_create,
    job_category_list,
    job_category_detail,
    job_category_update,
    job_category_delete,

    # Job Subcategories
    job_subcategory_create,
    job_subcategory_list,
    job_subcategory_detail,
    job_subcategory_update,
    job_subcategory_delete,
)


urlpatterns = [
    # Skills
    path("skills/", skill_list_create, name="skill-list-create"),
    path("skills/<int:skill_id>/", skill_detail, name="skill-detail"),

    # Qualifications
    path("qualifications/", qualification_list_create, name="qualification-list-create"),
    path("qualifications/<int:qualification_id>/", qualification_detail, name="qualification-detail"),

    # Languages
    path("languages/", language_list_create, name="language-list-create"),
    path("languages/<int:lang_id>/", language_detail, name="language-detail"),

    # Job Categories
    path("job-categories/create/", job_category_create, name="job-category-create"),
    path("job-categories/", job_category_list, name="job-category-list"),
    path("job-categories/<int:category_id>/", job_category_detail, name="job-category-detail"),
    path("job-categories/<int:category_id>/update/", job_category_update, name="job-category-update"),
    path("job-categories/<int:category_id>/delete/", job_category_delete, name="job-category-delete"),

    # Job Subcategories
    path("job-subcategories/create/", job_subcategory_create, name="job-subcategory-create"),
    path("job-subcategories/", job_subcategory_list, name="job-subcategory-list"),
    path("job-subcategories/<int:subcategory_id>/", job_subcategory_detail, name="job-subcategory-detail"),
    path("job-subcategories/<int:subcategory_id>/update/", job_subcategory_update, name="job-subcategory-update"),
    path("job-subcategories/<int:subcategory_id>/delete/", job_subcategory_delete, name="job-subcategory-delete"),
]

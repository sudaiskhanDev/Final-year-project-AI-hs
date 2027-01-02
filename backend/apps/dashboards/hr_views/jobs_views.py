
from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import HRProfile
from apps.masterdata.models import Skill, Qualification
from apps.recruitment.models import Job, JobSkill, JobQualification
from apps.recruitment.serializers.job_serializers import JobSerializer


# ============================================================
# HELPERS
# ============================================================

def check_hr_role(request):
    if request.user.role != "hr":
        return Response(
            {
                "success": False,
                "message": "Only HR users can manage jobs.",
                "data": None,
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    return None


def get_hr_profile(request):
    try:
        return HRProfile.objects.get(user=request.user)
    except HRProfile.DoesNotExist:
        return None


def validate_masterdata_ids(raw_ids, model, field_name):
    """
    Validate a list of masterdata IDs.
    Returns (valid_ids, error_response).
    """

    if not isinstance(raw_ids, list):
        return None, Response(
            {
                "success": False,
                "message": f"{field_name} must be a list of IDs.",
                "data": {field_name: "Expected a list."},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if any(
        isinstance(item, bool) or not isinstance(item, int)
        for item in raw_ids
    ):
        return None, Response(
            {
                "success": False,
                "message": f"{field_name} must contain integer IDs.",
                "data": {field_name: "Invalid ID format."},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if len(raw_ids) != len(set(raw_ids)):
        return None, Response(
            {
                "success": False,
                "message": f"Duplicate IDs are not allowed in {field_name}.",
                "data": {field_name: "Duplicate IDs found."},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    existing_ids = set(
        model.objects.filter(pk__in=raw_ids).values_list("pk", flat=True)
    )

    invalid_ids = set(raw_ids) - existing_ids

    if invalid_ids:
        return None, Response(
            {
                "success": False,
                "message": f"Some {field_name} do not exist.",
                "data": {
                    field_name: f"Invalid IDs: {sorted(invalid_ids)}"
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    return raw_ids, None


def job_response_data(job):
    """
    Return job details with required skills and qualifications.
    """

    job_data = JobSerializer(job).data

    job_data["skills"] = [
        {
            "skill_id": item.skill_id,
            "skill_name": item.skill.skill_name,
        }
        for item in job.skills.select_related("skill").all()
    ]

    job_data["qualifications"] = [
        {
            "qualification_id": item.qualification_id,
            "qualification_name": item.qualification.qualification_name,
        }
        for item in job.qualifications.select_related(
            "qualification"
        ).all()
    ]

    return job_data


def get_job_queryset():
    return Job.objects.select_related(
        "hr",
        "hr__user",
        "category",
        "subcategory",
    ).prefetch_related(
        "skills__skill",
        "qualifications__qualification",
    )


# ============================================================
# HR JOB LIST + CREATE
# GET  /api/dashboards/hr/jobs/
# POST /api/dashboards/hr/jobs/
# ============================================================

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def hr_jobs_list_create(request):

    role_error = check_hr_role(request)
    if role_error:
        return role_error

    hr = get_hr_profile(request)

    if hr is None:
        return Response(
            {
                "success": False,
                "message": "HR profile not found.",
                "data": None,
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    # --------------------------------------------------------
    # LIST MY JOBS
    # --------------------------------------------------------

    if request.method == "GET":

        jobs = get_job_queryset().filter(hr=hr)

        data = [
            job_response_data(job)
            for job in jobs
        ]

        return Response(
            {
                "success": True,
                "message": "Your jobs fetched successfully.",
                "total": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )

    # --------------------------------------------------------
    # CREATE JOB
    # --------------------------------------------------------

    request_data = request.data.copy()

    skills_input = request_data.pop("skills", [])
    qualifications_input = request_data.pop("qualifications", [])

    # HR identity must come from authenticated user.
    # Ignore any hr/hr_id supplied by frontend.
    request_data.pop("hr", None)
    request_data.pop("hr_id", None)

    skill_ids, skill_error = validate_masterdata_ids(
        skills_input,
        Skill,
        "skills",
    )

    if skill_error:
        return skill_error

    qualification_ids, qualification_error = validate_masterdata_ids(
        qualifications_input,
        Qualification,
        "qualifications",
    )

    if qualification_error:
        return qualification_error

    serializer = JobSerializer(data=request_data)

    if not serializer.is_valid():
        return Response(
            {
                "success": False,
                "message": "Job validation failed.",
                "data": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        with transaction.atomic():

            job = serializer.save(hr=hr)

            JobSkill.objects.bulk_create([
                JobSkill(job=job, skill_id=skill_id)
                for skill_id in skill_ids
            ])

            JobQualification.objects.bulk_create([
                JobQualification(
                    job=job,
                    qualification_id=qualification_id,
                )
                for qualification_id in qualification_ids
            ])

        job = get_job_queryset().get(pk=job.pk)

        return Response(
            {
                "success": True,
                "message": "Job posted successfully.",
                "data": job_response_data(job),
            },
            status=status.HTTP_201_CREATED,
        )

    except Exception:
        return Response(
            {
                "success": False,
                "message": "An error occurred while creating the job.",
                "data": None,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


# ============================================================
# HR JOB DETAIL + UPDATE + DELETE
# GET    /api/dashboards/hr/jobs/<job_id>/
# PATCH  /api/dashboards/hr/jobs/<job_id>/
# PUT    /api/dashboards/hr/jobs/<job_id>/
# DELETE /api/dashboards/hr/jobs/<job_id>/
# ============================================================

@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def hr_job_detail(request, job_id):

    role_error = check_hr_role(request)
    if role_error:
        return role_error

    hr = get_hr_profile(request)

    if hr is None:
        return Response(
            {
                "success": False,
                "message": "HR profile not found.",
                "data": None,
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    # HR can access only their own job.
    job = get_object_or_404(
        get_job_queryset().filter(hr=hr),
        pk=job_id,
    )

    # --------------------------------------------------------
    # GET JOB DETAIL
    # --------------------------------------------------------

    if request.method == "GET":

        return Response(
            {
                "success": True,
                "message": "Job details fetched successfully.",
                "data": job_response_data(job),
            },
            status=status.HTTP_200_OK,
        )

    # --------------------------------------------------------
    # DELETE JOB
    # --------------------------------------------------------

    if request.method == "DELETE":

        job.delete()

        return Response(
            {
                "success": True,
                "message": "Job deleted successfully.",
                "data": None,
            },
            status=status.HTTP_200_OK,
        )

    # --------------------------------------------------------
    # UPDATE JOB
    # --------------------------------------------------------

    request_data = request.data.copy()

    skills_provided = "skills" in request_data
    qualifications_provided = "qualifications" in request_data

    skills_input = request_data.pop("skills", None)
    qualifications_input = request_data.pop("qualifications", None)

    # HR identity cannot be changed through update.
    request_data.pop("hr", None)
    request_data.pop("hr_id", None)

    skill_ids = None
    qualification_ids = None

    if skills_provided:

        skill_ids, skill_error = validate_masterdata_ids(
            skills_input,
            Skill,
            "skills",
        )

        if skill_error:
            return skill_error

    if qualifications_provided:

        qualification_ids, qualification_error = validate_masterdata_ids(
            qualifications_input,
            Qualification,
            "qualifications",
        )

        if qualification_error:
            return qualification_error

    serializer = JobSerializer(
        job,
        data=request_data,
        partial=(request.method == "PATCH"),
    )

    if not serializer.is_valid():
        return Response(
            {
                "success": False,
                "message": "Job validation failed.",
                "data": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        with transaction.atomic():

            updated_job = serializer.save()

            if skills_provided:

                JobSkill.objects.filter(job=updated_job).delete()

                JobSkill.objects.bulk_create([
                    JobSkill(
                        job=updated_job,
                        skill_id=skill_id,
                    )
                    for skill_id in skill_ids
                ])

            if qualifications_provided:

                JobQualification.objects.filter(
                    job=updated_job
                ).delete()

                JobQualification.objects.bulk_create([
                    JobQualification(
                        job=updated_job,
                        qualification_id=qualification_id,
                    )
                    for qualification_id in qualification_ids
                ])

        updated_job = get_job_queryset().get(pk=updated_job.pk)

        return Response(
            {
                "success": True,
                "message": "Job updated successfully.",
                "data": job_response_data(updated_job),
            },
            status=status.HTTP_200_OK,
        )

    except Exception:
        return Response(
            {
                "success": False,
                "message": "An error occurred while updating the job.",
                "data": None,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

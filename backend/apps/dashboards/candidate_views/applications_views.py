
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import CandidateProfile
from apps.recruitment.models import Application


# ============================================================
# GET CURRENT CANDIDATE
# ============================================================

def get_current_candidate(request):

    user = request.user

    if not user or not user.is_authenticated:
        return None, Response({
            "success": False,
            "message": "Authentication required.",
            "data": None,
        }, status=status.HTTP_401_UNAUTHORIZED)

    if user.role != "candidate":
        return None, Response({
            "success": False,
            "message": "Candidate access required.",
            "data": None,
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        candidate = CandidateProfile.objects.get(user=user)
    except CandidateProfile.DoesNotExist:
        return None, Response({
            "success": False,
            "message": "Candidate profile not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    return candidate, None


# ============================================================
# CREATE APPLICATION
# POST /candidate/my-applications/
# ============================================================

@api_view(["POST"])
def candidate_create_application(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    job_id = request.data.get("job_id")
    resume_id = request.data.get("resume_id")

    if not job_id:
        return Response({
            "success": False,
            "message": "job_id is required.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    if not resume_id:
        return Response({
            "success": False,
            "message": "resume_id is required.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    from apps.recruitment.models import Job
    from apps.candidates.models import Resume

    try:
        job = Job.objects.get(job_id=job_id)
    except Job.DoesNotExist:
        return Response({
            "success": False,
            "message": "Job not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    try:
        resume = Resume.objects.get(
            resume_id=resume_id,
            candidate=candidate
        )
    except Resume.DoesNotExist:
        return Response({
            "success": False,
            "message": "Resume not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    if Application.objects.filter(candidate=candidate, job=job).exists():
        return Response({
            "success": False,
            "message": "You have already applied for this job.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    application = Application.objects.create(
        candidate=candidate,
        job=job,
        resume=resume,
        application_status="applied",
    )

    return Response({
        "success": True,
        "message": "Application created successfully.",
        "data": {
            "application_id": application.application_id,
            "job_id": job.job_id,
            "resume_id": resume.resume_id,
            "application_status": application.application_status,
            "applied_at": application.applied_at,
        },
    }, status=status.HTTP_201_CREATED)


# ============================================================
# READ ALL APPLICATIONS
# GET /candidate/my-applications/
# ============================================================

@api_view(["GET"])
def candidate_my_applications(request):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    applications = (
        Application.objects
        .filter(candidate=candidate)
        .select_related("job", "resume")
        .order_by("-applied_at")
    )

    data = []

    for application in applications:
        data.append({
            "application_id": application.application_id,
            "job_id": application.job.job_id,
            "job_title": application.job.job_title,
            "job_description": application.job.job_description,
            "required_exp": application.job.required_exp,
            "due_date": application.job.due_date,
            "resume_id": (
                application.resume.resume_id
                if application.resume else None
            ),
            "resume_name": (
                application.resume.file_name
                if application.resume else None
            ),
            "application_status": application.application_status,
            "applied_at": application.applied_at,
        })

    return Response({
        "success": True,
        "message": "Applications fetched successfully.",
        "data": data,
    }, status=status.HTTP_200_OK)


# ============================================================
# READ SINGLE APPLICATION
# GET /candidate/my-applications/<application_id>/
# ============================================================

@api_view(["GET"])
def candidate_application_detail(request, application_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    try:
        application = (
            Application.objects
            .select_related("job", "resume")
            .get(
                application_id=application_id,
                candidate=candidate
            )
        )
    except Application.DoesNotExist:
        return Response({
            "success": False,
            "message": "Application not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    return Response({
        "success": True,
        "message": "Application fetched successfully.",
        "data": {
            "application_id": application.application_id,
            "job_id": application.job.job_id,
            "job_title": application.job.job_title,
            "job_description": application.job.job_description,
            "required_exp": application.job.required_exp,
            "due_date": application.job.due_date,
            "resume_id": (
                application.resume.resume_id
                if application.resume else None
            ),
            "resume_name": (
                application.resume.file_name
                if application.resume else None
            ),
            "application_status": application.application_status,
            "applied_at": application.applied_at,
        },
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE APPLICATION
# PATCH /candidate/my-applications/<application_id>/update/
# ============================================================

@api_view(["PATCH"])
def candidate_update_application(request, application_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    try:
        application = Application.objects.get(
            application_id=application_id,
            candidate=candidate
        )
    except Application.DoesNotExist:
        return Response({
            "success": False,
            "message": "Application not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    resume_id = request.data.get("resume_id")

    if not resume_id:
        return Response({
            "success": False,
            "message": "resume_id is required.",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    from apps.candidates.models import Resume

    try:
        resume = Resume.objects.get(
            resume_id=resume_id,
            candidate=candidate
        )
    except Resume.DoesNotExist:
        return Response({
            "success": False,
            "message": "Resume not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    application.resume = resume
    application.save(update_fields=["resume"])

    return Response({
        "success": True,
        "message": "Application updated successfully.",
        "data": {
            "application_id": application.application_id,
            "resume_id": resume.resume_id,
            "resume_name": resume.file_name,
            "application_status": application.application_status,
        },
    }, status=status.HTTP_200_OK)


# ============================================================
# DELETE APPLICATION
# DELETE /candidate/my-applications/<application_id>/delete/
# ============================================================

@api_view(["DELETE"])
def candidate_delete_application(request, application_id):

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    try:
        application = Application.objects.get(
            application_id=application_id,
            candidate=candidate
        )
    except Application.DoesNotExist:
        return Response({
            "success": False,
            "message": "Application not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    application.delete()

    return Response({
        "success": True,
        "message": "Application deleted successfully.",
        "data": None,
    }, status=status.HTTP_200_OK)

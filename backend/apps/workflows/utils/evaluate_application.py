# """
# Evaluate Application Workflow.

# Orchestrates:
#   1. Validate application exists
#   2. Delegate scoring to hiring.services.matching_service
#   3. Return response dict

# This is the "workflow layer" — it decides WHAT to do.
# The actual scoring logic lives in hiring/services/matching_service.py.
# """

# from apps.recruitment.models import Application
# from apps.hiring.services.matching_service import evaluate_application as _evaluate


# def evaluate_application_workflow(application_id: int) -> dict:
#     """
#     Full evaluate-application workflow.

#     Args:
#         application_id: Application PK

#     Returns:
#         dict with scores, verdict, matched/missing skills

#     Raises:
#         ValueError: for validation errors (404, 400)
#     """

#     # ---------- 1. Validate application exists ----------
#     try:
#         Application.objects.only("application_id").get(pk=application_id)
#     except Application.DoesNotExist:
#         raise ValueError(f"Application #{application_id} not found")

#     # ---------- 2. Delegate to service ----------
#     # Service handles: parse CV, compute scores, save ResumeMatching
#     return _evaluate(application_id)


"""
Evaluate Application Workflow.

Orchestrates:
  1. Validate application exists
  2. Delegate scoring to hiring.services.matching_service
  3. Update application status
  4. Create candidate notification
  5. Return evaluation result
"""

from django.db import transaction

from apps.recruitment.models import Application
from apps.notifications.models import Notification
from apps.hiring.services.matching_service import (
    evaluate_application as _evaluate,
)


@transaction.atomic
def evaluate_application_workflow(application_id: int) -> dict:

    # ---------- 1. Validate application exists ----------
    try:
        application = (
            Application.objects
            .select_related("candidate__user", "job")
            .get(pk=application_id)
        )
    except Application.DoesNotExist:
        raise ValueError(f"Application #{application_id} not found")

    # ---------- 2. Run evaluation ----------
    result = _evaluate(application_id)

    # ---------- 3. Determine verdict ----------
    verdict = result.get("verdict")

    if verdict == "shortlist":
        application.application_status = "shortlisted"

        title = "Application Shortlisted"
        message = (
            f"Congratulations! Your application for "
            f"{application.job.job_title} has been shortlisted."
        )
        notification_type = "application_shortlisted"

    elif verdict == "reject":
        application.application_status = "rejected"

        title = "Application Update"
        message = (
            f"Your application for {application.job.job_title} "
            f"was not shortlisted."
        )
        notification_type = "application_rejected"

    else:
        raise ValueError(f"Invalid evaluation verdict: {verdict}")

    # ---------- 4. Update application ----------
    application.save(update_fields=["application_status"])

    # ---------- 5. Create notification ----------
    Notification.objects.create(
        user=application.candidate.user,
        title=title,
        message=message,
        notification_type=notification_type,
        related_url="/candidate/applications",
    )

    # ---------- 6. Return result ----------
    return result


from apps.workflows.utils.apply_job import apply_for_job
from apps.workflows.utils.evaluate_application import (
    evaluate_application_workflow,
)
from apps.recruitment.models import Application


def process_application(
    candidate_id,
    job_id,
    uploaded_file=None,
    resume_id=None,
):
    """
    Complete application workflow:

    1. Create application.
    2. Evaluate submitted resume.
    3. Update application status based on evaluation.
    4. Return application and evaluation results.

    Application remains saved if evaluation fails.
    """

    # --------------------------------------------------
    # 1. Create Application
    # --------------------------------------------------

    application_data = apply_for_job(
        candidate_id=candidate_id,
        job_id=job_id,
        uploaded_file=uploaded_file,
        resume_id=resume_id,
    )

    application_id = application_data["application_id"]

    # --------------------------------------------------
    # 2. Evaluate Application
    # --------------------------------------------------

    evaluation_result = evaluate_application_workflow(
        application_id
    )

    # --------------------------------------------------
    # 3. Determine Application Status
    # --------------------------------------------------

    verdict = evaluation_result.get("verdict")

    status_mapping = {
        "shortlist": "shortlisted",
        "reject": "rejected",
    }

    if verdict not in status_mapping:
        raise ValueError(
            f"Unexpected evaluation verdict: {verdict}"
        )

    new_status = status_mapping[verdict]

    # --------------------------------------------------
    # 4. Update Application Status in Database
    # --------------------------------------------------

    application = Application.objects.get(
        application_id=application_id
    )

    application.application_status = new_status

    application.save(
        update_fields=["application_status"]
    )

    # --------------------------------------------------
    # 5. Return Final Result
    # --------------------------------------------------

    return {
        "application_id": application.application_id,
        "resume_id": application_data["resume_id"],
        "job_id": application_data["job_id"],
        "application_status": application.application_status,
        "applied_at": application_data["applied_at"],
        "evaluation": evaluation_result,
    }

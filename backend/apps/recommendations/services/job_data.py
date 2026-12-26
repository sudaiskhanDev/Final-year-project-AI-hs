
from datetime import date

from apps.recruitment.models import Job


def get_job_matching_data():
    """
    Database se tamam eligible jobs ka matching-related
    data fetch karta hai.

    Data sources:
    1. Job - Job Title
    2. Job - Job Description
    3. JobSkill - Required Skills
    4. JobQualification - Required Qualifications

    Returns:
        List of dictionaries containing job matching data.
    """

    # Step 1: Fetch eligible jobs
    jobs = (
        Job.objects
        .filter(due_date__gte=date.today())
        .prefetch_related(
            "skills__skill",
            "qualifications__qualification",
        )
        .order_by("job_id")
    )

    jobs_data = []

    # Step 2: Process each job
    for job in jobs:

        # Fetch job required skills
        skills_data = [
            {
                "id": item.skill.skill_id,
                "name": item.skill.skill_name,
            }
            for item in job.skills.all()
        ]

        # Fetch job required qualifications
        qualifications_data = [
            {
                "id": item.qualification.qualification_id,
                "name": item.qualification.qualification_name,
            }
            for item in job.qualifications.all()
        ]

        # Step 3: Prepare job data
        job_data = {
            "job_id": job.job_id,

            "job_title": job.job_title,

            "job_description": job.job_description,

            "skills": skills_data,

            "qualifications": qualifications_data,
        }

        jobs_data.append(job_data)

    # Step 4: Return all jobs
    return jobs_data

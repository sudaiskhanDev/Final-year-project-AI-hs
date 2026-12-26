
from apps.accounts.models import CandidateProfile
from apps.candidates.models import CandidateSkill, CandidateQualification


def get_candidate_matching_data(user):
    """
    Logged-in candidate ka matching-related data fetch karta hai.

    Data sources:
    1. CandidateProfile - Professional Headline
    2. CandidateProfile - Professional Summary
    3. CandidateSkill - Skills
    4. CandidateQualification - Qualifications

    Returns:
        Dictionary containing candidate matching data.
    """

    # Step 1: Authentication check
    if not user or not user.is_authenticated:
        raise ValueError("User must be authenticated.")

    # Step 2: Candidate role check
    if user.role != "candidate":
        raise ValueError("Only candidate users can access matching data.")

    # Step 3: Candidate profile fetch
    candidate = CandidateProfile.objects.get(user=user)

    # Step 4: Candidate skills fetch
    candidate_skills = (
        CandidateSkill.objects
        .filter(candidate=candidate)
        .select_related("skill")
        .order_by("skill__skill_name")
    )

    skills_data = [
        {
            "id": item.skill.skill_id,
            "name": item.skill.skill_name,
        }
        for item in candidate_skills
    ]

    # Step 5: Candidate qualifications fetch
    candidate_qualifications = (
        CandidateQualification.objects
        .filter(candidate=candidate)
        .select_related("qualification")
        .order_by("qualification__qualification_name")
    )

    qualifications_data = [
        {
            "id": item.qualification.qualification_id,
            "name": item.qualification.qualification_name,
        }
        for item in candidate_qualifications
    ]

    # Step 6: Prepare final candidate data
    candidate_data = {
        "candidate_id": candidate.candidate_id,

        "headline": candidate.professional_headline or "",

        "summary": candidate.professional_summary or "",

        "skills": skills_data,

        "qualifications": qualifications_data,
    }

    return candidate_data

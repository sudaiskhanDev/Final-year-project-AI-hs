
from datetime import date
import logging

from django.db import transaction
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import CandidateProfile

from apps.candidates.models import (
    CandidateSkill,
    CandidateQualification,
    CandLanguage,
    CandExperience,
)

from apps.masterdata.models import (
    Skill,
    Qualification,
    Language,
)

from apps.candidates.services.cv_processing import process_candidate_cv


logger = logging.getLogger(__name__)


# ============================================================
# HELPERS
# ============================================================

def get_current_candidate(request):

    if request.user.role != "candidate":
        return None, Response(
            {
                "success": False,
                "message": "Candidate account required.",
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    try:
        candidate = CandidateProfile.objects.get(
            user=request.user
        )

        return candidate, None

    except CandidateProfile.DoesNotExist:

        return None, Response(
            {
                "success": False,
                "message": "Candidate profile not found.",
            },
            status=status.HTTP_404_NOT_FOUND,
        )


def validate_id_list(values, field_name):

    if not isinstance(values, list):
        raise ValueError(
            f"{field_name} must be a list."
        )

    result = []

    for value in values:

        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value <= 0
        ):
            raise ValueError(
                f"Invalid ID provided in {field_name}."
            )

        if value not in result:
            result.append(value)

    return result


def validate_master_ids(model, ids, field_name):

    records = model.objects.in_bulk(ids)

    missing_ids = [
        item_id
        for item_id in ids
        if item_id not in records
    ]

    if missing_ids:
        raise ValueError(
            f"Invalid {field_name} IDs: {missing_ids}"
        )

    return records


def validate_iso_date(value, field_name, required=False):

    if value in (None, ""):

        if required:
            raise ValueError(
                f"{field_name} is required."
            )

        return None

    try:
        return date.fromisoformat(str(value))

    except (ValueError, TypeError):

        raise ValueError(
            f"{field_name} must use YYYY-MM-DD format."
        )


# ============================================================
# STEP 2: MATCH CV DATA
# ============================================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def process_candidate_cv_view(request):

    """
    Match extracted CV data against JobNest master records.

    This endpoint does not save candidate records.
    """

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    if not isinstance(request.data, dict) or not request.data:

        return Response(
            {
                "success": False,
                "message": "Valid CV parser data is required.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:

        processed_data = process_candidate_cv(
            request.data
        )

        return Response(
            {
                "success": True,
                "message": (
                    "CV processed successfully. "
                    "Please review the extracted information."
                ),
                "candidate_id": candidate.candidate_id,
                "data": processed_data,
            },
            status=status.HTTP_200_OK,
        )

    except Exception:

        logger.exception("CV processing failed")

        return Response(
            {
                "success": False,
                "message": "An error occurred while processing CV data.",
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


# ============================================================
# STEP 3: CONFIRM AND SAVE CV DATA
# ============================================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def confirm_candidate_cv_view(request):

    """
    Save only candidate-approved CV information.

    Supported data:
    1. Skills
    2. Qualifications
    3. Languages
    4. Experience
    5. Professional Summary

    No master records are created.
    No existing candidate records are deleted.
    """

    candidate, error_response = get_current_candidate(request)

    if error_response:
        return error_response

    if not isinstance(request.data, dict):

        return Response(
            {
                "success": False,
                "message": "Invalid confirmation data.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:

        # ----------------------------------------------------
        # 1. READ AND VALIDATE SKILL IDS
        # ----------------------------------------------------

        skill_ids = validate_id_list(
            request.data.get("skills", []),
            "skills",
        )

        skill_records = validate_master_ids(
            Skill,
            skill_ids,
            "skill",
        )

        # ----------------------------------------------------
        # 2. READ AND VALIDATE QUALIFICATION IDS
        # ----------------------------------------------------

        qualification_ids = validate_id_list(
            request.data.get("qualifications", []),
            "qualifications",
        )

        qualification_records = validate_master_ids(
            Qualification,
            qualification_ids,
            "qualification",
        )

        # ----------------------------------------------------
        # 3. VALIDATE LANGUAGES AND PROFICIENCY
        # ----------------------------------------------------

        languages = request.data.get("languages", [])

        if not isinstance(languages, list):
            raise ValueError(
                "languages must be a list."
            )

        proficiency_choices = dict(
            CandLanguage.PROFICIENCY_CHOICES
        )

        validated_languages = []
        seen_language_ids = set()

        for item in languages:

            if not isinstance(item, dict):
                raise ValueError(
                    "Each language must be an object."
                )

            lang_id = item.get("lang_id")
            proficiency = item.get("proficiency_lvl")

            if (
                not isinstance(lang_id, int)
                or isinstance(lang_id, bool)
                or lang_id <= 0
            ):
                raise ValueError(
                    "Invalid language ID."
                )

            if lang_id in seen_language_ids:
                raise ValueError(
                    "Duplicate language IDs are not allowed."
                )

            seen_language_ids.add(lang_id)

            if proficiency not in proficiency_choices:
                raise ValueError(
                    f"Invalid proficiency level for language ID {lang_id}."
                )

            validated_languages.append({
                "lang_id": lang_id,
                "proficiency_lvl": proficiency,
            })

        language_ids = [
            item["lang_id"]
            for item in validated_languages
        ]

        language_records = validate_master_ids(
            Language,
            language_ids,
            "language",
        )

        # ----------------------------------------------------
        # 4. VALIDATE EXPERIENCE
        # ----------------------------------------------------

        experiences = request.data.get("experience", [])

        if not isinstance(experiences, list):
            raise ValueError(
                "experience must be a list."
            )

        validated_experiences = []

        for index, item in enumerate(experiences):

            if not isinstance(item, dict):
                raise ValueError(
                    f"Invalid experience record at index {index}."
                )

            if item.get("is_valid") is False:
                raise ValueError(
                    f"Experience record {index + 1} is not valid."
                )

            company_name = str(
                item.get("company_name") or ""
            ).strip()

            designation = str(
                item.get("designation") or ""
            ).strip()

            if not company_name:
                raise ValueError(
                    f"Company name is required in experience record {index + 1}."
                )

            if not designation:
                raise ValueError(
                    f"Designation is required in experience record {index + 1}."
                )

            if len(company_name) > 200:
                raise ValueError(
                    f"Company name is too long in experience record {index + 1}."
                )

            if len(designation) > 150:
                raise ValueError(
                    f"Designation is too long in experience record {index + 1}."
                )

            start_date = validate_iso_date(
                item.get("start_date"),
                "start_date",
                required=True,
            )

            end_date = validate_iso_date(
                item.get("end_date"),
                "end_date",
            )

            if end_date and end_date < start_date:
                raise ValueError(
                    f"End date cannot be earlier than start date "
                    f"in experience record {index + 1}."
                )

            validated_experiences.append({
                "company_name": company_name,
                "designation": designation,
                "start_date": start_date,
                "end_date": end_date,
            })

        # ----------------------------------------------------
        # 5. VALIDATE PROFESSIONAL SUMMARY
        # ----------------------------------------------------

        update_summary = (
            "professional_summary" in request.data
        )

        professional_summary = None

        if update_summary:

            professional_summary = request.data.get(
                "professional_summary"
            )

            if professional_summary is None:
                professional_summary = ""

            if not isinstance(professional_summary, str):
                raise ValueError(
                    "Professional summary must be text."
                )

            professional_summary = professional_summary.strip()

        # ----------------------------------------------------
        # 6. SAVE ALL DATA IN ONE TRANSACTION
        # ----------------------------------------------------

        saved_counts = {
            "skills": 0,
            "qualifications": 0,
            "languages": 0,
            "experience": 0,
        }

        existing_counts = {
            "skills": 0,
            "qualifications": 0,
            "languages": 0,
            "experience": 0,
        }

        with transaction.atomic():

            # -----------------------------------------------
            # SAVE SKILLS
            # -----------------------------------------------

            for skill_id in skill_ids:

                _, created = CandidateSkill.objects.get_or_create(
                    candidate=candidate,
                    skill=skill_records[skill_id],
                )

                if created:
                    saved_counts["skills"] += 1
                else:
                    existing_counts["skills"] += 1

            # -----------------------------------------------
            # SAVE QUALIFICATIONS
            # -----------------------------------------------

            for qualification_id in qualification_ids:

                _, created = CandidateQualification.objects.get_or_create(
                    candidate=candidate,
                    qualification=qualification_records[
                        qualification_id
                    ],
                )

                if created:
                    saved_counts["qualifications"] += 1
                else:
                    existing_counts["qualifications"] += 1

            # -----------------------------------------------
            # SAVE LANGUAGES
            # -----------------------------------------------

            for item in validated_languages:

                language = language_records[
                    item["lang_id"]
                ]

                candidate_language, created = (
                    CandLanguage.objects.get_or_create(
                        candidate=candidate,
                        language=language,
                        defaults={
                            "proficiency_lvl": item[
                                "proficiency_lvl"
                            ],
                        },
                    )
                )

                if created:

                    saved_counts["languages"] += 1

                else:

                    existing_counts["languages"] += 1

                    # Update proficiency if candidate changed it.
                    if (
                        candidate_language.proficiency_lvl
                        != item["proficiency_lvl"]
                    ):

                        candidate_language.proficiency_lvl = (
                            item["proficiency_lvl"]
                        )

                        candidate_language.save(
                            update_fields=["proficiency_lvl"]
                        )

            # -----------------------------------------------
            # SAVE EXPERIENCE
            # -----------------------------------------------

            for item in validated_experiences:

                already_exists = CandExperience.objects.filter(
                    candidate=candidate,
                    company_name=item["company_name"],
                    designation=item["designation"],
                    start_date=item["start_date"],
                    end_date=item["end_date"],
                ).exists()

                if already_exists:

                    existing_counts["experience"] += 1
                    continue

                CandExperience.objects.create(
                    candidate=candidate,
                    company_name=item["company_name"],
                    designation=item["designation"],
                    start_date=item["start_date"],
                    end_date=item["end_date"],
                )

                saved_counts["experience"] += 1

            # -----------------------------------------------
            # SAVE PROFESSIONAL SUMMARY
            # -----------------------------------------------

            if update_summary:

                candidate.professional_summary = (
                    professional_summary
                )

                candidate.save(
                    update_fields=["professional_summary"]
                )

        return Response(
            {
                "success": True,
                "message": "CV information saved successfully.",
                "database_saved": True,
                "candidate_id": candidate.candidate_id,
                "saved": saved_counts,
                "already_existing": existing_counts,
                "professional_summary_updated": update_summary,
            },
            status=status.HTTP_200_OK,
        )

    except ValueError as error:

        return Response(
            {
                "success": False,
                "message": str(error),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    except Exception:

        logger.exception(
            "Candidate CV confirmation and saving failed"
        )

        return Response(
            {
                "success": False,
                "message": (
                    "An error occurred while saving CV information. "
                    "No partial changes were committed."
                ),
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

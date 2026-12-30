
import re
import calendar

from datetime import date
from difflib import get_close_matches

from apps.masterdata.models import Skill, Qualification, Language


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_text(value):

    if not value:
        return ""

    value = str(value).strip().lower()
    value = value.replace("&", " and ")
    value = re.sub(r"[^a-z0-9+#. ]", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


# ============================================================
# SKILL ALIASES
# ============================================================

SKILL_ALIASES = {
    "react js": "react",
    "reactjs": "react",
    "react.js": "react",

    "node js": "node.js",
    "nodejs": "node.js",

    "vue js": "vue.js",
    "vuejs": "vue.js",

    "next js": "next.js",
    "nextjs": "next.js",

    "nuxt js": "nuxt.js",
    "nuxtjs": "nuxt.js",

    "js": "javascript",

    "html5": "html",
    "css3": "css",

    "restful api": "rest apis",
    "restful apis": "rest apis",
    "rest api": "rest apis",

    "ml": "machine learning",
    "ai": "artificial intelligence",

    "postgres": "postgresql",
    "mongo": "mongodb",
}


def canonicalize_skill(value):

    normalized = normalize_text(value)

    return SKILL_ALIASES.get(
        normalized,
        normalized
    )


# ============================================================
# QUALIFICATION ALIASES
# ============================================================

QUALIFICATION_ALIASES = {

    "bachelor": "bachelor",
    "bachelors": "bachelor",
    "bachelor degree": "bachelor",
    "bachelors degree": "bachelor",
    "bachelor s degree": "bachelor",

    "bs": "bs",
    "bsc": "bsc",
    "bscs": "bscs",
    "be": "be",
    "bba": "bba",

    "master": "master",
    "masters": "master",
    "master degree": "master",
    "masters degree": "master",
    "master s degree": "master",

    "ms": "ms",
    "msc": "msc",
    "mcs": "mcs",
    "mba": "mba",

    "phd": "phd",
    "ph.d.": "phd",
    "ph d": "phd",
    "doctorate": "phd",
}


def canonicalize_qualification(value):

    normalized = normalize_text(value)

    return QUALIFICATION_ALIASES.get(
        normalized,
        normalized
    )


# ============================================================
# LANGUAGE PROFICIENCY
# ============================================================

PROFICIENCY_ALIASES = {

    "basic": "basic",
    "beginner": "basic",
    "elementary": "basic",

    "intermediate": "intermediate",
    "conversational": "intermediate",

    "fluent": "fluent",
    "advanced": "fluent",
    "proficient": "fluent",
    "professional": "fluent",

    "native or bilingual": "native",
    "native": "native",
    "mother tongue": "native",
}


def normalize_proficiency(value):

    normalized = normalize_text(value)

    return PROFICIENCY_ALIASES.get(normalized)


# ============================================================
# GENERAL HELPERS
# ============================================================

def unique_strings(values):

    result = []
    seen = set()

    for value in values:

        if not isinstance(value, str):
            continue

        value = value.strip()

        if not value:
            continue

        normalized = normalize_text(value)

        if normalized in seen:
            continue

        seen.add(normalized)
        result.append(value)

    return result


def get_master_records(queryset, id_field, name_field):

    return list(
        queryset.values(
            id_field,
            name_field
        )
    )


def deduplicate_master_records(records, id_field):

    result = []
    seen_ids = set()

    for record in records:

        master_id = record[id_field]

        if master_id in seen_ids:
            continue

        seen_ids.add(master_id)
        result.append(record)

    return result


def format_suggestion_records(records, id_field, name_field):

    result = []
    seen_ids = set()

    for record in records:

        master_id = record[id_field]

        if master_id in seen_ids:
            continue

        seen_ids.add(master_id)

        result.append({
            "id": master_id,
            "name": record[name_field],
        })

    return result


# ============================================================
# MASTER TABLE MATCHING
# ============================================================

def match_master_records(
    extracted_values,
    master_records,
    id_field,
    name_field,
    canonicalizer=None,
):

    """
    Matching priority:

    1. Exact matching
    2. Controlled alias matching
    3. Fuzzy suggestions

    Fuzzy suggestions are never automatically approved.
    """

    if canonicalizer is None:
        canonicalizer = normalize_text

    exact_lookup = {}
    canonical_lookup = {}

    for record in master_records:

        master_name = record[name_field]

        normalized_name = normalize_text(master_name)
        canonical_name = canonicalizer(master_name)

        if normalized_name:

            exact_lookup.setdefault(
                normalized_name,
                []
            ).append(record)

        if canonical_name:

            canonical_lookup.setdefault(
                canonical_name,
                []
            ).append(record)

    matched_by_id = {}
    unmatched = []
    suggestions = []

    for raw_value in unique_strings(extracted_values):

        normalized_value = normalize_text(raw_value)
        canonical_value = canonicalizer(raw_value)

        if not normalized_value or not canonical_value:
            continue

        selected_records = []
        match_type = None

        # ----------------------------------------------------
        # EXACT MATCH
        # ----------------------------------------------------

        exact_records = deduplicate_master_records(
            exact_lookup.get(normalized_value, []),
            id_field,
        )

        if len(exact_records) == 1:

            selected_records = exact_records
            match_type = "exact"

        elif len(exact_records) > 1:

            suggestions.append({
                "raw_value": raw_value,
                "reason": "ambiguous_exact_match",
                "suggestions": format_suggestion_records(
                    exact_records,
                    id_field,
                    name_field,
                ),
            })

            continue

        # ----------------------------------------------------
        # ALIAS MATCH
        # ----------------------------------------------------

        if not selected_records:

            alias_records = deduplicate_master_records(
                canonical_lookup.get(canonical_value, []),
                id_field,
            )

            preferred_records = [
                record
                for record in alias_records
                if normalize_text(record[name_field])
                == canonical_value
            ]

            if len(preferred_records) == 1:

                selected_records = preferred_records
                match_type = "alias"

            elif len(preferred_records) > 1:

                suggestions.append({
                    "raw_value": raw_value,
                    "reason": "ambiguous_alias_match",
                    "suggestions": format_suggestion_records(
                        preferred_records,
                        id_field,
                        name_field,
                    ),
                })

                continue

            elif len(alias_records) == 1:

                selected_records = alias_records
                match_type = "alias"

            elif len(alias_records) > 1:

                suggestions.append({
                    "raw_value": raw_value,
                    "reason": "ambiguous_alias_match",
                    "suggestions": format_suggestion_records(
                        alias_records,
                        id_field,
                        name_field,
                    ),
                })

                continue

        # ----------------------------------------------------
        # SAVE MATCH IN MEMORY
        # ----------------------------------------------------

        if selected_records:

            record = selected_records[0]
            master_id = record[id_field]

            if master_id not in matched_by_id:

                matched_by_id[master_id] = {
                    "id": master_id,
                    "name": record[name_field],
                    "match_type": match_type,
                    "matched_raw_values": [],
                }

            elif (
                match_type == "exact"
                and matched_by_id[master_id]["match_type"] != "exact"
            ):

                matched_by_id[master_id]["match_type"] = "exact"

            if raw_value not in matched_by_id[master_id][
                "matched_raw_values"
            ]:

                matched_by_id[master_id][
                    "matched_raw_values"
                ].append(raw_value)

            continue

        # ----------------------------------------------------
        # FUZZY SUGGESTIONS
        # ----------------------------------------------------

        available_names = list(canonical_lookup.keys())

        close_names = get_close_matches(
            canonical_value,
            available_names,
            n=3,
            cutoff=0.78,
        )

        if close_names:

            suggested_records = []

            for close_name in close_names:

                suggested_records.extend(
                    canonical_lookup[close_name]
                )

            suggestions.append({
                "raw_value": raw_value,
                "reason": "fuzzy_match",
                "suggestions": format_suggestion_records(
                    suggested_records,
                    id_field,
                    name_field,
                ),
            })

        else:

            unmatched.append(raw_value)

    return {
        "matched": list(matched_by_id.values()),
        "unmatched": unmatched,
        "suggestions": suggestions,
    }


# ============================================================
# SKILLS EXTRACTION
# ============================================================

def extract_skills(cv_data):

    skills_data = cv_data.get("skills") or {}

    if not isinstance(skills_data, dict):
        return []

    all_skills = skills_data.get("all_skills")

    if isinstance(all_skills, list) and all_skills:
        return unique_strings(all_skills)

    combined = []

    for key in (
        "technical_skills",
        "soft_skills",
        "tools_and_technologies",
    ):

        values = skills_data.get(key, [])

        if isinstance(values, list):
            combined.extend(values)

    return unique_strings(combined)


# ============================================================
# QUALIFICATIONS EXTRACTION - UPDATED
# ============================================================

def extract_qualifications(cv_data):

    extracted = []

    # --------------------------------------------------------
    # 1. EXISTING QUALIFICATIONS
    # --------------------------------------------------------

    qualifications = cv_data.get("qualifications") or []

    if isinstance(qualifications, list):

        for item in qualifications:

            if isinstance(item, str):

                extracted.append(item)

            elif isinstance(item, dict):

                value = (
                    item.get("qualification")
                    or item.get("qualification_name")
                    or item.get("degree")
                    or item.get("name")
                )

                if value:
                    extracted.append(str(value).strip())

    # --------------------------------------------------------
    # 2. EDUCATION
    # --------------------------------------------------------

    education = cv_data.get("education") or []

    if isinstance(education, list):

        for item in education:

            if not isinstance(item, dict):
                continue

            degree = str(
                item.get("degree") or ""
            ).strip()

            field_of_study = str(
                item.get("field_of_study") or ""
            ).strip()

            # Combine degree and field of study
            if degree and field_of_study:

                qualification = (
                    f"{degree} {field_of_study}"
                )

                extracted.append(qualification)

            elif degree:

                extracted.append(degree)

            elif field_of_study:

                extracted.append(field_of_study)

    return unique_strings(extracted)


# ============================================================
# LANGUAGE EXTRACTION AND MATCHING
# ============================================================

def extract_languages(cv_data):

    languages = cv_data.get("languages") or []

    if not isinstance(languages, list):
        return []

    result = []
    seen = set()

    for item in languages:

        if isinstance(item, str):

            language_name = item
            proficiency = ""

        elif isinstance(item, dict):

            language_name = (
                item.get("language")
                or item.get("name")
                or ""
            )

            proficiency = (
                item.get("proficiency")
                or item.get("level")
                or ""
            )

        else:
            continue

        language_name = str(language_name).strip()

        if not language_name:
            continue

        key = normalize_text(language_name)

        if key in seen:
            continue

        seen.add(key)

        normalized_level = normalize_proficiency(
            proficiency
        )

        result.append({
            "language": language_name,
            "raw_proficiency": str(proficiency),
            "proficiency_lvl": normalized_level,
            "proficiency_valid": normalized_level is not None,
        })

    return result


def match_languages(extracted_languages, master_records):

    language_names = [
        item["language"]
        for item in extracted_languages
    ]

    matching = match_master_records(
        extracted_values=language_names,
        master_records=master_records,
        id_field="lang_id",
        name_field="language_name",
    )

    proficiency_lookup = {
        normalize_text(item["language"]): item
        for item in extracted_languages
    }

    for matched in matching["matched"]:

        details = []

        for raw_value in matched["matched_raw_values"]:

            language_data = proficiency_lookup.get(
                normalize_text(raw_value),
                {},
            )

            details.append({
                "raw_value": raw_value,
                "raw_proficiency": language_data.get(
                    "raw_proficiency", ""
                ),
                "proficiency_lvl": language_data.get(
                    "proficiency_lvl"
                ),
                "proficiency_valid": language_data.get(
                    "proficiency_valid", False
                ),
            })

        matched["proficiency_details"] = details

    return matching


# ============================================================
# EXPERIENCE DATE NORMALIZATION
# ============================================================

def normalize_experience_date(value, is_end_date=False):

    if not value:
        return None

    value = str(value).strip().lower()

    if value in (
        "present",
        "current",
        "currently",
        "ongoing",
    ):

        return None

    # YYYY-MM-DD

    try:

        parsed = date.fromisoformat(value)

        return parsed.isoformat()

    except ValueError:
        pass

    # YYYY-MM

    match = re.fullmatch(
        r"(\d{4})-(\d{1,2})",
        value,
    )

    if match:

        year = int(match.group(1))
        month = int(match.group(2))

        if month < 1 or month > 12:

            raise ValueError(
                "Invalid month in experience date."
            )

        day = (
            calendar.monthrange(year, month)[1]
            if is_end_date
            else 1
        )

        return date(year, month, day).isoformat()

    # YYYY

    match = re.fullmatch(
        r"\d{4}",
        value,
    )

    if match:

        year = int(value)

        if is_end_date:

            return date(
                year,
                12,
                31
            ).isoformat()

        return date(
            year,
            1,
            1
        ).isoformat()

    raise ValueError(
        f"Unsupported experience date format: {value}"
    )


# ============================================================
# EXPERIENCE PREPARATION
# ============================================================

def prepare_experiences(cv_data):

    experiences = cv_data.get("experience") or []

    if not isinstance(experiences, list):
        return []

    prepared = []

    for index, item in enumerate(experiences):

        if not isinstance(item, dict):
            continue

        company = str(
            item.get("company") or ""
        ).strip()

        designation = str(
            item.get("job_title")
            or item.get("position")
            or ""
        ).strip()

        raw_start = item.get("start_date")
        raw_end = item.get("end_date")

        is_current = (
            item.get("is_current") is True
            or str(item.get("is_current", "")).lower()
            in ("true", "1", "yes")
            or str(raw_end or "").strip().lower()
            in ("present", "current", "currently", "ongoing")
        )

        errors = []

        if not company:
            errors.append("Company name is missing.")

        if not designation:
            errors.append("Job designation is missing.")

        try:

            start_date = normalize_experience_date(
                raw_start
            )

        except ValueError as error:

            start_date = None
            errors.append(str(error))

        try:

            end_date = normalize_experience_date(
                raw_end,
                is_end_date=True,
            )

        except ValueError as error:

            end_date = None
            errors.append(str(error))

        if not start_date:

            errors.append(
                "Valid start date is required."
            )

        if start_date and end_date and end_date < start_date:

            errors.append(
                "End date cannot be earlier than start date."
            )

        prepared.append({

            "index": index,

            "company_name": company,

            "designation": designation,

            "start_date": start_date,

            "end_date": end_date,

            "is_current": is_current,

            "is_valid": len(errors) == 0,

            "validation_errors": errors,
        })

    return prepared


# ============================================================
# TOTAL EXPERIENCE CALCULATION
# ============================================================

def calculate_total_experience_years(experiences):

    """
    Calculate total experience in months.

    Overlapping employment periods are counted only once.
    Current jobs use today's date as their end date.
    """

    intervals = []

    today = date.today()

    for item in experiences:

        if not item["is_valid"]:
            continue

        start_date = date.fromisoformat(
            item["start_date"]
        )

        if item["end_date"]:

            end_date = date.fromisoformat(
                item["end_date"]
            )

        elif item["is_current"]:

            end_date = today

        else:
            continue

        start_month = (
            start_date.year * 12
            + start_date.month
        )

        end_month = (
            end_date.year * 12
            + end_date.month
        )

        if end_month < start_month:
            continue

        intervals.append(
            (start_month, end_month)
        )

    if not intervals:
        return 0.0

    intervals.sort()

    merged = []

    current_start, current_end = intervals[0]

    for start, end in intervals[1:]:

        if start <= current_end + 1:

            current_end = max(
                current_end,
                end
            )

        else:

            merged.append(
                (current_start, current_end)
            )

            current_start, current_end = start, end

    merged.append(
        (current_start, current_end)
    )

    total_months = sum(
        end - start + 1
        for start, end in merged
    )

    return round(
        total_months / 12,
        2
    )


# ============================================================
# MAIN CV PROCESSING SERVICE
# ============================================================

def process_candidate_cv(cv_data):

    """
    Process only the five required CV sections:

    1. Skills
    2. Qualifications
    3. Languages
    4. Professional Summary
    5. Experience

    Also calculates total experience.

    IMPORTANT:
    No candidate database records are created,
    updated or deleted in this function.
    """

    if not isinstance(cv_data, dict):

        raise ValueError(
            "CV parser data must be a JSON object."
        )

    # --------------------------------------------------------
    # 1. LOAD MASTER TABLES
    # --------------------------------------------------------

    skill_records = get_master_records(
        Skill.objects.all(),
        "skill_id",
        "skill_name",
    )

    qualification_records = get_master_records(
        Qualification.objects.all(),
        "qualification_id",
        "qualification_name",
    )

    language_records = get_master_records(
        Language.objects.all(),
        "lang_id",
        "language_name",
    )

    # --------------------------------------------------------
    # 2. SKILLS
    # --------------------------------------------------------

    extracted_skills = extract_skills(
        cv_data
    )

    skills_result = match_master_records(
        extracted_values=extracted_skills,
        master_records=skill_records,
        id_field="skill_id",
        name_field="skill_name",
        canonicalizer=canonicalize_skill,
    )

    # --------------------------------------------------------
    # 3. QUALIFICATIONS
    # --------------------------------------------------------

    extracted_qualifications = extract_qualifications(
        cv_data
    )

    qualifications_result = match_master_records(
        extracted_values=extracted_qualifications,
        master_records=qualification_records,
        id_field="qualification_id",
        name_field="qualification_name",
        canonicalizer=canonicalize_qualification,
    )

    # --------------------------------------------------------
    # 4. LANGUAGES
    # --------------------------------------------------------

    extracted_languages = extract_languages(
        cv_data
    )

    languages_result = match_languages(
        extracted_languages,
        language_records,
    )

    # --------------------------------------------------------
    # 5. EXPERIENCE
    # --------------------------------------------------------

    prepared_experiences = prepare_experiences(
        cv_data
    )

    total_experience_years = calculate_total_experience_years(
        prepared_experiences
    )

    # --------------------------------------------------------
    # 6. PROFESSIONAL SUMMARY
    # --------------------------------------------------------

    summary = cv_data.get("summary") or ""

    if not isinstance(summary, str):
        summary = str(summary)

    summary = summary.strip()

    # --------------------------------------------------------
    # 7. PROCESSING SUMMARY
    # --------------------------------------------------------

    processing_summary = {

        "skills": {

            "extracted": len(extracted_skills),

            "matched": len(
                skills_result["matched"]
            ),

            "unmatched": len(
                skills_result["unmatched"]
            ),

            "suggestions": len(
                skills_result["suggestions"]
            ),

            "review_required": len(
                skills_result["suggestions"]
            ),
        },

        "qualifications": {

            "extracted": len(
                extracted_qualifications
            ),

            "matched": len(
                qualifications_result["matched"]
            ),

            "unmatched": len(
                qualifications_result["unmatched"]
            ),

            "suggestions": len(
                qualifications_result["suggestions"]
            ),

            "review_required": len(
                qualifications_result["suggestions"]
            ),
        },

        "languages": {

            "extracted": len(
                extracted_languages
            ),

            "matched": len(
                languages_result["matched"]
            ),

            "unmatched": len(
                languages_result["unmatched"]
            ),

            "suggestions": len(
                languages_result["suggestions"]
            ),

            "review_required": len(
                languages_result["suggestions"]
            ),
        },

        "experience": {

            "extracted": len(
                prepared_experiences
            ),

            "valid": sum(
                1
                for item in prepared_experiences
                if item["is_valid"]
            ),

            "invalid": sum(
                1
                for item in prepared_experiences
                if not item["is_valid"]
            ),
        },

        "professional_summary": {
            "available": bool(summary),
        },

        "total_experience_years": total_experience_years,
    }

    # --------------------------------------------------------
    # 8. FINAL PROCESSING RESPONSE
    # --------------------------------------------------------

    return {

        "summary": summary,

        "skills": skills_result,

        "qualifications": qualifications_result,

        "languages": languages_result,

        "experience": prepared_experiences,

        "total_experience_years": total_experience_years,

        "processing_summary": processing_summary,

        "requires_candidate_review": True,

        "database_saved": False,
    }

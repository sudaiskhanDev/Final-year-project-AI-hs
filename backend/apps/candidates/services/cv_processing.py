import re
import calendar

from datetime import date
from difflib import get_close_matches

from apps.masterdata.models import Skill, Qualification, Language


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_text(value):
    """
    Normalize text for consistent matching.

    Examples:
        React.js       -> react.js
        RESTful APIs   -> restful apis
        Scikit-Learn   -> scikit-learn
    """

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
        normalized,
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
        normalized,
    )


# ============================================================
# LANGUAGE PROFICIENCY MAPPING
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
    """
    Remove duplicate strings while preserving original order.
    """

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
    """
    Convert master table records into a consistent list.
    """

    return list(
        queryset.values(id_field, name_field)
    )


def deduplicate_master_records(
    records,
    id_field,
):
    """
    Remove duplicate master records by ID.
    """

    result = []
    seen_ids = set()

    for record in records:

        master_id = record[id_field]

        if master_id in seen_ids:
            continue

        seen_ids.add(master_id)
        result.append(record)

    return result


def format_suggestion_records(
    records,
    id_field,
    name_field,
):
    """
    Prepare suggestions for frontend review.
    """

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
# MASTER DATA MATCHING ENGINE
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

    Important rules:

    - Exact matching uses original normalized names.
    - Alias matching uses canonical names.
    - One extracted entry cannot automatically match
      multiple master IDs.
    - Ambiguous matches require candidate review.
    - Fuzzy matching never automatically approves a match.
    """

    if canonicalizer is None:
        canonicalizer = normalize_text

    # --------------------------------------------------------
    # 1. Build separate exact and canonical lookups
    # --------------------------------------------------------

    exact_lookup = {}
    canonical_lookup = {}

    for record in master_records:

        master_name = record[name_field]

        # Original normalized name.
        normalized_name = normalize_text(master_name)

        # Canonicalized name.
        canonical_name = canonicalizer(master_name)

        if normalized_name:

            exact_lookup.setdefault(
                normalized_name,
                [],
            ).append(record)

        if canonical_name:

            canonical_lookup.setdefault(
                canonical_name,
                [],
            ).append(record)

    # --------------------------------------------------------
    # 2. Prepare matching results
    # --------------------------------------------------------

    matched_by_id = {}

    unmatched = []

    suggestions = []

    # --------------------------------------------------------
    # 3. Process extracted values
    # --------------------------------------------------------

    for raw_value in unique_strings(extracted_values):

        normalized_value = normalize_text(raw_value)

        canonical_value = canonicalizer(raw_value)

        if not normalized_value or not canonical_value:
            continue

        selected_records = []
        match_type = None

        # ----------------------------------------------------
        # STEP A: EXACT MATCHING
        # ----------------------------------------------------

        exact_records = deduplicate_master_records(
            exact_lookup.get(normalized_value, []),
            id_field,
        )

        if exact_records:

            if len(exact_records) == 1:

                selected_records = exact_records
                match_type = "exact"

            else:

                # Multiple records have the same normalized
                # name. Do not automatically select all.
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
        # STEP B: CONTROLLED ALIAS MATCHING
        # ----------------------------------------------------

        if not selected_records:

            alias_records = deduplicate_master_records(
                canonical_lookup.get(canonical_value, []),
                id_field,
            )

            if alias_records:

                # Prefer the master record whose original
                # normalized name equals the canonical target.
                #
                # Example:
                # React    -> canonical target "react"
                # React.js -> canonical target "react"
                #
                # If both are present in master data, the
                # canonical target "React" is preferred for
                # an alias such as "React JS".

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

                else:

                    # More than one possible master record.
                    # Do not automatically approve.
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
        # STEP C: SAVE APPROVED MATCH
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

            else:

                # Exact match has higher priority than alias.
                if (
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
        # STEP D: FUZZY SUGGESTIONS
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

    # --------------------------------------------------------
    # 4. Final matching result
    # --------------------------------------------------------

    return {
        "matched": list(matched_by_id.values()),
        "unmatched": unmatched,
        "suggestions": suggestions,
    }


# ============================================================
# SKILLS EXTRACTION
# ============================================================

def extract_skills(cv_data):
    """
    Prefer all_skills.
    If unavailable, combine individual skill categories.
    """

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
# QUALIFICATIONS EXTRACTION
# ============================================================

def extract_qualifications(cv_data):
    """
    Extract qualifications from:
    - qualifications[]
    - education[].degree

    Degree and field are kept separate.
    Combined degree + field is also considered.
    """

    extracted = []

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
                    extracted.append(value)

    education = cv_data.get("education") or []

    if isinstance(education, list):

        for item in education:

            if not isinstance(item, dict):
                continue

            degree = item.get("degree")
            field = item.get("field_of_study")

            if degree:
                extracted.append(degree)

            if degree and field:

                combined = f"{degree} {field}"

                extracted.append(combined)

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
                    "raw_proficiency",
                    "",
                ),

                "proficiency_lvl": language_data.get(
                    "proficiency_lvl"
                ),

                "proficiency_valid": language_data.get(
                    "proficiency_valid",
                    False,
                ),
            })

        matched["proficiency_details"] = details

    return matching


# ============================================================
# EXPERIENCE DATE NORMALIZATION
# ============================================================

def normalize_experience_date(value, is_end_date=False):
    """
    Supported formats:
        YYYY-MM-DD
        YYYY-MM
        YYYY
        present / current

    Returns ISO date string or None.
    """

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

        return date(
            year,
            month,
            day,
        ).isoformat()

    # YYYY
    match = re.fullmatch(r"\d{4}", value)

    if match:

        year = int(value)

        if is_end_date:

            return date(
                year,
                12,
                31,
            ).isoformat()

        return date(
            year,
            1,
            1,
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

        errors = []

        if not company:
            errors.append(
                "Company name is missing."
            )

        if not designation:
            errors.append(
                "Job designation is missing."
            )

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

        if start_date and end_date:

            if end_date < start_date:

                errors.append(
                    "End date cannot be earlier than start date."
                )

        responsibilities = item.get("responsibilities") or []

        technologies = item.get("technologies") or []

        if not isinstance(responsibilities, list):
            responsibilities = []

        if not isinstance(technologies, list):
            technologies = []

        prepared.append({
            "index": index,

            "company_name": company,

            "designation": designation,

            "location": item.get("location"),

            "employment_type": item.get("employment_type"),

            "start_date": start_date,

            "end_date": end_date,

            "is_current": (
                item.get("is_current") is True
                or str(item.get("is_current", "")).lower()
                in ("true", "1", "yes")
            ),

            "duration_months": item.get("duration_months"),

            "responsibilities": responsibilities,

            "technologies": unique_strings(technologies),

            "raw_text": item.get("raw_text"),

            "is_valid": len(errors) == 0,

            "validation_errors": errors,
        })

    return prepared


# ============================================================
# MAIN CV PROCESSING SERVICE
# ============================================================

def process_candidate_cv(cv_data):
    """
    Main CV processing function.

    IMPORTANT:
    This function does not create, update or delete
    any candidate database records.
    """

    if not isinstance(cv_data, dict):

        raise ValueError(
            "CV parser data must be a JSON object."
        )

    # --------------------------------------------------------
    # 1. Load master data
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
    # 2. Extract and match skills
    # --------------------------------------------------------

    extracted_skills = extract_skills(cv_data)

    skills_result = match_master_records(
        extracted_values=extracted_skills,

        master_records=skill_records,

        id_field="skill_id",

        name_field="skill_name",

        canonicalizer=canonicalize_skill,
    )

    # --------------------------------------------------------
    # 3. Extract and match qualifications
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
    # 4. Extract and match languages
    # --------------------------------------------------------

    extracted_languages = extract_languages(
        cv_data
    )

    languages_result = match_languages(
        extracted_languages,
        language_records,
    )

    # --------------------------------------------------------
    # 5. Prepare experience
    # --------------------------------------------------------

    prepared_experiences = prepare_experiences(
        cv_data
    )

    # --------------------------------------------------------
    # 6. Extract summary and personal information
    # --------------------------------------------------------

    summary = cv_data.get("summary") or ""

    personal_information = (
        cv_data.get("personal_information") or {}
    )

    if not isinstance(personal_information, dict):
        personal_information = {}

    # --------------------------------------------------------
    # 7. Projects and certifications for review
    # --------------------------------------------------------

    projects = cv_data.get("projects") or []

    certifications = cv_data.get("certifications") or []

    if not isinstance(projects, list):
        projects = []

    if not isinstance(certifications, list):
        certifications = []

    # --------------------------------------------------------
    # 8. Processing summary
    # --------------------------------------------------------

    processing_summary = {

        "skills": {
            "extracted": len(extracted_skills),

            "matched": len(skills_result["matched"]),

            "unmatched": len(skills_result["unmatched"]),

            "suggestions": len(skills_result["suggestions"]),

            "review_required": len(skills_result["suggestions"]),
        },

        "qualifications": {
            "extracted": len(extracted_qualifications),

            "matched": len(qualifications_result["matched"]),

            "unmatched": len(qualifications_result["unmatched"]),

            "suggestions": len(qualifications_result["suggestions"]),

            "review_required": len(
                qualifications_result["suggestions"]
            ),
        },

        "languages": {
            "extracted": len(extracted_languages),

            "matched": len(languages_result["matched"]),

            "unmatched": len(languages_result["unmatched"]),

            "suggestions": len(languages_result["suggestions"]),

            "review_required": len(languages_result["suggestions"]),
        },

        "experience": {
            "extracted": len(prepared_experiences),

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

        "projects": len(projects),

        "certifications": len(certifications),
    }

    # --------------------------------------------------------
    # 9. Final response
    # --------------------------------------------------------

    return {

        "personal_information": personal_information,

        "summary": summary,

        "skills": skills_result,

        "qualifications": qualifications_result,

        "languages": languages_result,

        "experience": prepared_experiences,

        "projects": projects,

        "certifications": certifications,

        "total_experience_years": cv_data.get(
            "total_experience_years"
        ),

        "metadata": cv_data.get("metadata") or {},

        "processing_summary": processing_summary,

        "requires_candidate_review": True,

        "database_saved": False,
    }
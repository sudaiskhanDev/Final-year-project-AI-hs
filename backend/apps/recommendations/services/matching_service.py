
from functools import lru_cache
from pathlib import Path

from sentence_transformers import SentenceTransformer, util


# --------------------------------------------------
# 1. Local Semantic Model Path
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[3]

MODEL_PATH = BASE_DIR / "ai_models" / "job_matching_model"


# --------------------------------------------------
# 2. Load Semantic Model
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_semantic_model():
    """
    Model ko local project directory se sirf ek dafa load karega.
    Agli requests mein cached model reuse hoga.
    Internet download ki zaroorat nahi hogi.
    """

    if not MODEL_PATH.is_dir():
        raise FileNotFoundError(
            f"Job matching model not found at: {MODEL_PATH}"
        )

    return SentenceTransformer(
        str(MODEL_PATH),
        local_files_only=True
    )


# --------------------------------------------------
# 3. Structured Matching
# --------------------------------------------------

def calculate_structured_match(candidate_items, job_items):
    """
    Candidate aur Job ke skills/qualifications
    ko database IDs ke through compare karta hai.
    """

    candidate_ids = {
        item["id"] for item in candidate_items
    }

    matched_items = [
        item for item in job_items
        if item["id"] in candidate_ids
    ]

    missing_items = [
        item for item in job_items
        if item["id"] not in candidate_ids
    ]

    total_required = len(job_items)
    total_matched = len(matched_items)

    score = (
        round((total_matched / total_required) * 100, 2)
        if total_required > 0
        else None
    )

    return {
        "score": score,
        "matched_count": total_matched,
        "required_count": total_required,
        "matched": matched_items,
        "missing": missing_items,
    }


# --------------------------------------------------
# 4. Semantic Matching
# --------------------------------------------------

def calculate_semantic_matches(candidate_data, jobs_data):
    """
    Candidate headline aur summary ko job title
    aur description ke meaning ke saath compare karta hai.

    Output raw cosine similarity hai, percentage nahi.
    """

    headline = (candidate_data.get("headline") or "").strip()
    summary = (candidate_data.get("summary") or "").strip()

    semantic_results = {
        job["job_id"]: {
            "headline_similarity": None,
            "summary_similarity": None,
        }
        for job in jobs_data
    }

    # Store text pairs for batch processing
    job_texts = []
    comparison_pairs = []

    for index, job in enumerate(jobs_data):

        job_title = (job.get("job_title") or "").strip()
        job_description = (
            job.get("job_description") or ""
        ).strip()

        # Headline vs Job Title + Description
        job_context = " ".join(
            part for part in [job_title, job_description]
            if part
        )

        if headline and job_context:
            job_texts.append(job_context)
            comparison_pairs.append(
                (index, "headline_similarity")
            )

        # Summary vs Job Description
        if summary and job_description:
            job_texts.append(job_description)
            comparison_pairs.append(
                (index, "summary_similarity")
            )

    # No valid text comparisons available
    if not comparison_pairs:
        return semantic_results

    model = get_semantic_model()

    # Encode candidate texts only once
    candidate_embeddings = {}

    if headline and any(
        field == "headline_similarity"
        for _, field in comparison_pairs
    ):
        candidate_embeddings["headline_similarity"] = model.encode(
            headline,
            convert_to_tensor=True,
            normalize_embeddings=True,
        )

    if summary and any(
        field == "summary_similarity"
        for _, field in comparison_pairs
    ):
        candidate_embeddings["summary_similarity"] = model.encode(
            summary,
            convert_to_tensor=True,
            normalize_embeddings=True,
        )

    # Encode all job texts together
    job_embeddings = model.encode(
        job_texts,
        convert_to_tensor=True,
        normalize_embeddings=True,
    )

    # Calculate cosine similarity
    for text_index, (job_index, field) in enumerate(comparison_pairs):

        similarity = util.cos_sim(
            candidate_embeddings[field],
            job_embeddings[text_index],
        ).item()

        job_id = jobs_data[job_index]["job_id"]

        semantic_results[job_id][field] = round(
            float(similarity), 4
        )

    return semantic_results


# --------------------------------------------------
# 5. Hybrid Matching Engine
# --------------------------------------------------

def match_candidate_with_jobs(candidate_data, jobs_data):
    """
    Structured + Semantic matching ko combine karta hai.

    Abhi final overall score calculate nahi hota.
    Dono methods ke individual results return hote hain.
    """

    semantic_results = calculate_semantic_matches(
        candidate_data,
        jobs_data,
    )

    matching_results = []

    for job in jobs_data:

        # Structured skill matching
        skill_result = calculate_structured_match(
            candidate_data.get("skills", []),
            job.get("skills", []),
        )

        # Structured qualification matching
        qualification_result = calculate_structured_match(
            candidate_data.get("qualifications", []),
            job.get("qualifications", []),
        )

        # Semantic matching
        semantic_result = semantic_results[job["job_id"]]

        matching_results.append({
            "job_id": job["job_id"],
            "job_title": job["job_title"],

            "structured_matching": {
                "skills": skill_result,
                "qualifications": qualification_result,
            },

            "semantic_matching": semantic_result,
        })

    return matching_results

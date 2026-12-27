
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



# --------------------------------------------------
# 5. Hybrid Matching Engine
# --------------------------------------------------

def match_candidate_with_jobs(candidate_data, jobs_data):
    """
    Candidate ko tamam jobs ke saath match karta hai.

    Structured + Semantic matching calculate karta hai
    aur har job ka final weighted score bhi nikalta hai.
    """

    # Step 1: Calculate semantic matching for all jobs
    semantic_results = calculate_semantic_matches(
        candidate_data,
        jobs_data,
    )

    matching_results = []

    # Step 2: Process each job
    for job in jobs_data:

        # Skills matching
        skill_result = calculate_structured_match(
            candidate_data.get("skills", []),
            job.get("skills", []),
        )

        # Qualifications matching
        qualification_result = calculate_structured_match(
            candidate_data.get("qualifications", []),
            job.get("qualifications", []),
        )

        # Semantic matching
        semantic_result = semantic_results[job["job_id"]]

        # Step 3: Prepare individual matching result
        matching_result = {
            "job_id": job["job_id"],
            "job_title": job["job_title"],

            "structured_matching": {
                "skills": skill_result,
                "qualifications": qualification_result,
            },

            "semantic_matching": semantic_result,
        }

        # Step 4: Calculate final weighted score
        final_score = calculate_final_match_score(
            matching_result
        )

        # Step 5: Add final score
        matching_result["final_match_score"] = final_score

        # Step 6: Store complete result
        matching_results.append(matching_result)

    return matching_results




def calculate_final_match_score(matching_result):
    """
    Skills, Qualifications, Headline aur Summary
    ke scores ko weighted formula se combine karta hai.

    Weights:
    Skills         = 40%
    Qualifications = 20%
    Headline       = 15%
    Summary        = 25%
    """

    # 1. Get structured matching scores
    structured = matching_result.get(
        "structured_matching", {}
    )

    skills_score = structured.get(
        "skills", {}
    ).get("score")

    qualifications_score = structured.get(
        "qualifications", {}
    ).get("score")

    # 2. Get semantic matching scores
    semantic = matching_result.get(
        "semantic_matching", {}
    )

    headline_similarity = semantic.get(
        "headline_similarity"
    )

    summary_similarity = semantic.get(
        "summary_similarity"
    )

    # 3. Normalize cosine similarity to 0-100
    def normalize_similarity(value):
        if value is None:
            return None

        return max(0, min(100, (value + 1) * 50))

    headline_score = normalize_similarity(
        headline_similarity
    )

    summary_score = normalize_similarity(
        summary_similarity
    )

    # 4. Define weights
    weights = {
        "skills": 0.40,
        "qualifications": 0.20,
        "headline": 0.15,
        "summary": 0.25,
    }

    # 5. Collect available scores
    available_scores = {
        "skills": skills_score,
        "qualifications": qualifications_score,
        "headline": headline_score,
        "summary": summary_score,
    }

    # 6. Calculate weighted score
    total_weight = 0
    final_score = 0

    for component, score in available_scores.items():

        if score is not None:
            weight = weights[component]

            final_score += score * weight
            total_weight += weight

    # No matching data available
    if total_weight == 0:
        return None

    # 7. Adjust weights if some components are unavailable
    final_score = final_score / total_weight

    return round(final_score, 2)




# --------------------------------------------------
# 6. Filter Recommended Jobs
# --------------------------------------------------

def filter_recommended_jobs(matching_results, minimum_score=88):
    """
    Minimum matching score ke basis par jobs filter karta hai
    aur highest score wali job pehle return karta hai.
    """

    # Step 1: Keep jobs with a valid final score
    recommended_jobs = [
        job for job in matching_results
        if job.get("final_match_score") is not None
        and job["final_match_score"] >= minimum_score
    ]

    # Step 2: Sort jobs by final score (highest first)
    recommended_jobs.sort(
        key=lambda job: job["final_match_score"],
        reverse=True
    )

    # Step 3: Return recommended jobs
    return recommended_jobs
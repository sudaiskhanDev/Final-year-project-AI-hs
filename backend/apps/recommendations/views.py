
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import CandidateProfile

from apps.recommendations.services.candidate_data import (
    get_candidate_matching_data
)

from apps.recommendations.services.job_data import (
    get_job_matching_data
)

from apps.recommendations.services.matching_service import (
    match_candidate_with_jobs,
    filter_recommended_jobs
)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def recommendation_test_data(request):

    user = request.user

    # Check candidate role
    if user.role != "candidate":
        return Response({
            "success": False,
            "message": "Access denied. Candidate account required.",
            "data": None,
        }, status=status.HTTP_403_FORBIDDEN)

    # Check candidate profile
    try:
        CandidateProfile.objects.get(user=user)

    except CandidateProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "Candidate profile not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # Fetch candidate matching data
    candidate_data = get_candidate_matching_data(user)

    # Fetch eligible jobs
    jobs_data = get_job_matching_data()

    # Perform hybrid matching
    matching_results = match_candidate_with_jobs(
        candidate_data,
        jobs_data
    )

    # Minimum recommendation score
    minimum_match_score = 88

    # Filter recommended jobs
    recommended_jobs = filter_recommended_jobs(
        matching_results,
        minimum_score=minimum_match_score
    )

    return Response({
        "success": True,
        "message": "Recommendation matching completed successfully.",

        "data": {
            "candidate": candidate_data,

            # All eligible jobs
            "jobs": jobs_data,
            "total_jobs": len(jobs_data),

            # Matching calculations for all jobs
            "matching_results": matching_results,
            "total_matches_calculated": len(matching_results),

            # Filtered and sorted recommendations
            "recommended_jobs": recommended_jobs,
            "total_recommended_jobs": len(recommended_jobs),

            # Recommendation threshold
            "minimum_match_score": minimum_match_score,
        }

    }, status=status.HTTP_200_OK)

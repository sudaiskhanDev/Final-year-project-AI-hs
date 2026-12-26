
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import CandidateProfile

from apps.recommendations.services.candidate_data import (
    get_candidate_matching_data,
)

from apps.recommendations.services.job_data import (
    get_job_matching_data,
)


# ============================================================
# TEST RECOMMENDATION DATA API
# GET /api/recommendations/test-data/
# ============================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def recommendation_test_data(request):

    user = request.user

    # --------------------------------------------------------
    # 1. VERIFY CANDIDATE ROLE
    # --------------------------------------------------------

    if user.role != "candidate":
        return Response({
            "success": False,
            "message": "Access denied. Candidate account required.",
            "data": None,
        }, status=status.HTTP_403_FORBIDDEN)

    # --------------------------------------------------------
    # 2. VERIFY CANDIDATE PROFILE
    # --------------------------------------------------------

    try:
        CandidateProfile.objects.get(user=user)

    except CandidateProfile.DoesNotExist:
        return Response({
            "success": False,
            "message": "Candidate profile not found.",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # --------------------------------------------------------
    # 3. FETCH CANDIDATE MATCHING DATA
    # --------------------------------------------------------

    candidate_data = get_candidate_matching_data(user)

    # --------------------------------------------------------
    # 4. FETCH JOB MATCHING DATA
    # --------------------------------------------------------

    jobs_data = get_job_matching_data()

    # --------------------------------------------------------
    # 5. RETURN COMBINED RESPONSE
    # --------------------------------------------------------

    return Response({
        "success": True,
        "message": "Recommendation testing data fetched successfully.",
        "data": {
            "candidate": candidate_data,
            "jobs": jobs_data,
            "total_jobs": len(jobs_data),
        },
    }, status=status.HTTP_200_OK)

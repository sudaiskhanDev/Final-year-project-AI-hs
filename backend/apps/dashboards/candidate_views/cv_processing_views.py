
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.candidates.models import CandidateProfile
from apps.candidates.services.cv_processing import process_candidate_cv


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def process_candidate_cv_view(request):
    """
    Process extracted CV JSON and return matched master data.

    This API does NOT save anything to the database.
    It only prepares data for candidate review.
    """

    # 1. Verify candidate role
    if request.user.role != "candidate":
        return Response(
            {
                "success": False,
                "message": "Candidate account required."
            },
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Verify candidate profile
    try:
        candidate = CandidateProfile.objects.get(user=request.user)
    except CandidateProfile.DoesNotExist:
        return Response(
            {
                "success": False,
                "message": "Candidate profile not found."
            },
            status=status.HTTP_404_NOT_FOUND
        )

    # 3. Validate incoming CV parser JSON
    if not isinstance(request.data, dict):
        return Response(
            {
                "success": False,
                "message": "Invalid CV data. Expected a JSON object."
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    if not request.data:
        return Response(
            {
                "success": False,
                "message": "CV parser data is required."
            },
            status=status.HTTP_400_BAD_REQUEST
        )
 
    # 4. Process CV data
    try:
        processed_data = process_candidate_cv(request.data)

        return Response(
            {
                "success": True,
                "message": "CV processed successfully. Please review the extracted information.",
                "candidate_id": candidate.candidate_id,
                "data": processed_data
            },
            status=status.HTTP_200_OK
        )

    except Exception as e:
        # Log the actual error in the backend terminal
        import logging
        logger = logging.getLogger(__name__)
        logger.exception("CV processing failed")

        return Response(
            {
                "success": False,
                "message": "An error occurred while processing CV data.",
                "error": str(e)
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

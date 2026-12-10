from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.workflows.utils.evaluate_application import evaluate_application_workflow


@api_view(["POST"])
def evaluate_application_view(request, application_id):

    try:
        result = evaluate_application_workflow(application_id=int(application_id))
    except ValueError as e:
        return Response({
            "success": False,
            "message": str(e),
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)
    except FileNotFoundError as e:
        return Response({
            "success": False,
            "message": f"Resume file not found: {e}",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({
            "success": False,
            "message": f"Evaluation failed: {str(e)}",
            "data": None,
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return Response({
        "success": True,
        "message": "Application evaluated successfully",
        "data": result,
    }, status=status.HTTP_200_OK)
# from rest_framework.decorators import api_view, parser_classes
# from rest_framework.parsers import MultiPartParser, FormParser
# from rest_framework.response import Response
# from rest_framework import status

# from apps.workflows.utils.apply_job import apply_for_job


# # ============================================================
# # APPLY JOB
# # POST /api/workflows/apply-job/
# # Form-data:
# #   - candidate_id (required)
# #   - job_id (required)
# #   - file (optional)        -> new CV upload
# #   - resume_id (optional)   -> existing CV
# # At least one of file or resume_id is required.
# # ============================================================
# @api_view(["POST"])
# @parser_classes([MultiPartParser, FormParser])
# def apply_job_view(request):

#     candidate_id = request.POST.get("candidate_id") or request.data.get("candidate_id")
#     job_id = request.POST.get("job_id") or request.data.get("job_id")
#     uploaded_file = request.FILES.get("file")
#     resume_id = request.POST.get("resume_id") or request.data.get("resume_id")

#     # Validation
#     if not candidate_id or not job_id:
#         return Response({
#             "success": False,
#             "message": "candidate_id and job_id are required",
#             "data": None,
#         }, status=status.HTTP_400_BAD_REQUEST)

#     if not uploaded_file and not resume_id:
#         return Response({
#             "success": False,
#             "message": "Either 'file' or 'resume_id' is required",
#             "data": None,
#         }, status=status.HTTP_400_BAD_REQUEST)

#     try:
#         result = apply_for_job(
#             candidate_id=int(candidate_id),
#             job_id=int(job_id),
#             uploaded_file=uploaded_file,
#             resume_id=int(resume_id) if resume_id else None,
#         )
#     except ValueError as e:
#         return Response({
#             "success": False,
#             "message": str(e),
#             "data": None,
#         }, status=status.HTTP_400_BAD_REQUEST)
#     except Exception as e:
#         return Response({
#             "success": False,
#             "message": f"Server error: {str(e)}",
#             "data": None,
#         }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

#     return Response({
#         "success": True,
#         "message": "Application submitted",
#         "data": result,
#     }, status=status.HTTP_201_CREATED)




from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status

from apps.workflows.utils.process_application import process_application


# ============================================================
# APPLY JOB
# POST /api/workflows/apply-job/
#
# Form-data:
#   - candidate_id (required)
#   - job_id (required)
#   - file (optional)        -> new CV upload
#   - resume_id (optional)   -> existing CV
#
# Automatically:
#   1. Create Application
#   2. Evaluate CV
#   3. Calculate Matching Score
#   4. Update Application Status
# ============================================================

@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def apply_job_view(request):

    candidate_id = request.data.get("candidate_id")
    job_id = request.data.get("job_id")
    uploaded_file = request.FILES.get("file")
    resume_id = request.data.get("resume_id")

    # --------------------------------------------------
    # 1. Validate Request
    # --------------------------------------------------

    if not candidate_id or not job_id:
        return Response({
            "success": False,
            "message": "candidate_id and job_id are required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    if not uploaded_file and not resume_id:
        return Response({
            "success": False,
            "message": "Either 'file' or 'resume_id' is required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    # --------------------------------------------------
    # 2. Create Application + Automatic Evaluation
    # --------------------------------------------------

    try:
        result = process_application(
            candidate_id=int(candidate_id),
            job_id=int(job_id),
            uploaded_file=uploaded_file,
            resume_id=int(resume_id) if resume_id else None,
        )

    except ValueError as e:
        return Response({
            "success": False,
            "message": str(e),
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        return Response({
            "success": False,
            "message": f"Server error: {str(e)}",
            "data": None,
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # --------------------------------------------------
    # 3. Return Final Result
    # --------------------------------------------------

    return Response({
        "success": True,
        "message": "Application submitted and evaluated successfully",
        "data": result,
    }, status=status.HTTP_201_CREATED)

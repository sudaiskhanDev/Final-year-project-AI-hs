import os
import tempfile

from django.conf import settings

from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status

from apps.ai_services.services.cv_parser import parse_cv
from apps.ai_services.services.question_generator import generate_question
from apps.ai_services.services.answer_scorer import score_answer


# ============================================================
# GENERATE INTERVIEW QUESTION
# POST /api/ai/generate-question/
# Body: { job_title, job_description, required_experience, skills, question_type? }
# ============================================================
@api_view(["POST"])
def generate_question_view(request):

    required = ["job_title", "job_description", "required_experience", "skills"]
    missing = [f for f in required if not request.data.get(f)]
    if missing:
        return Response({
            "success": False,
            "message": f"Missing fields: {missing}",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        question = generate_question(
            job_title=request.data["job_title"],
            job_description=request.data["job_description"],
            required_experience=request.data["required_experience"],
            skills=request.data["skills"],
            question_type=request.data.get("question_type", "Scenario"),
        )
    except Exception as e:
        return Response({
            "success": False,
            "message": f"Model error: {str(e)}",
            "data": None,
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return Response({
        "success": True,
        "message": "Question generated",
        "data": {"question": question},
    }, status=status.HTTP_200_OK)


# ============================================================
# PARSE CV (upload file)
# POST /api/ai/parse-cv/
# Form-data: file (PDF/DOCX)
# ============================================================
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def parse_cv_view(request):

    uploaded_file = request.FILES.get("file")
    if not uploaded_file:
        return Response({
            "success": False,
            "message": "file is required (multipart form-data)",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    extension = os.path.splitext(uploaded_file.name)[1].lower()
    if extension not in [".pdf", ".docx"]:
        return Response({
            "success": False,
            "message": "Only PDF and DOCX files are allowed",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    # Temp file — parse_cv() path expect karta hai
    with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as temp_file:
        for chunk in uploaded_file.chunks():
            temp_file.write(chunk)
        temp_path = temp_file.name

    try:
        result = parse_cv(temp_path)
    except Exception as e:
        return Response({
            "success": False,
            "message": f"Parsing error: {str(e)}",
            "data": None,
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    finally:
        try:
            os.unlink(temp_path)
        except Exception:
            pass

    return Response({
        "success": True,
        "message": "CV parsed successfully",
        "data": result,
    }, status=status.HTTP_200_OK)


# ============================================================
# PARSE CV (existing resume by ID)
# POST /api/ai/parse-cv/<resume_id>/
# ============================================================
@api_view(["POST"])
def parse_cv_by_resume_id_view(request, resume_id):

    # Lazy import — circular dependency avoid
    from apps.candidates.models import Resume

    try:
        resume = Resume.objects.select_related("candidate__user").get(pk=resume_id)
    except Resume.DoesNotExist:
        return Response({
            "success": False,
            "message": "Resume not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # Auth check — resume kis candidate ka hai
    if not request.user.is_authenticated:
        return Response({
            "success": False,
            "message": "Authentication required",
            "data": None,
        }, status=status.HTTP_401_UNAUTHORIZED)

    if resume.candidate.user != request.user:
        return Response({
            "success": False,
            "message": "This resume does not belong to you",
            "data": None,
        }, status=status.HTTP_403_FORBIDDEN)

    if not resume.file_path:
        return Response({
            "success": False,
            "message": "Resume file path is missing",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    # DB mein "/media/resumes/xyz.pdf" → absolute path
    relative = resume.file_path.replace(settings.MEDIA_URL, "", 1)
    absolute_path = os.path.join(settings.MEDIA_ROOT, relative)

    if not os.path.exists(absolute_path):
        return Response({
            "success": False,
            "message": f"Resume file not found on disk: {absolute_path}",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    try:
        result = parse_cv(absolute_path)
    except Exception as e:
        return Response({
            "success": False,
            "message": f"Parsing error: {str(e)}",
            "data": None,
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return Response({
        "success": True,
        "message": "CV parsed successfully",
        "data": result,
    }, status=status.HTTP_200_OK)


# ============================================================
# SCORE ANSWER
# POST /api/ai/score-answer/
# Body: { question, answer }
# ============================================================
@api_view(["POST"])
def score_answer_view(request):

    question = request.data.get("question")
    answer = request.data.get("answer")

    if not question or not answer:
        return Response({
            "success": False,
            "message": "question and answer required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        result = score_answer(question, answer)
    except Exception as e:
        return Response({
            "success": False,
            "message": f"Scoring error: {str(e)}",
            "data": None,
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return Response({
        "success": True,
        "message": "Answer scored",
        "data": result,
    }, status=status.HTTP_200_OK)




    
# import os
# import tempfile

# from django.conf import settings
# from django.views.decorators.csrf import csrf_exempt
# from django.views.decorators.http import require_http_methods

# from apps.ai_services.services.cv_parser import parse_cv
# from apps.ai_services.services.question_generator import generate_question
# from utils.response import success_response, error_response
# from utils.validators import parse_json, require_fields


# # ============================================================
# # GENERATE INTERVIEW QUESTION
# # POST /api/ai/generate-question/
# # Body: { job_title, job_description, required_experience, skills, question_type? }
# # ============================================================
# @csrf_exempt
# @require_http_methods(["POST"])
# def generate_question_view(request):
#     data, err = parse_json(request)
#     if err:
#         return error_response(err, status=400)

#     err = require_fields(data, ["job_title", "job_description", "required_experience", "skills"])
#     if err:
#         return error_response(err, status=400)

#     try:
#         question = generate_question(
#             job_title=data["job_title"],
#             job_description=data["job_description"],
#             required_experience=data["required_experience"],
#             skills=data["skills"],
#             question_type=data.get("question_type", "Scenario"),
#         )
#     except Exception as e:
#         return error_response(f"Model error: {str(e)}", status=500)

#     return success_response(
#         {"question": question},
#         message="Question generated",
#     )


# # ============================================================
# # PARSE CV (upload file)
# # POST /api/ai/parse-cv/
# # Form-data: file (PDF/DOCX)
# # ============================================================
# @csrf_exempt
# @require_http_methods(["POST"])
# def parse_cv_view(request):
#     uploaded_file = request.FILES.get("file")
#     if not uploaded_file:
#         return error_response("file is required (multipart form-data)", status=400)

#     extension = os.path.splitext(uploaded_file.name)[1].lower()
#     if extension not in [".pdf", ".docx"]:
#         return error_response("Only PDF and DOCX files are allowed", status=400)

#     # Temp file banao — parse_cv() path expect karta hai
#     with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as temp_file:
#         for chunk in uploaded_file.chunks():
#             temp_file.write(chunk)
#         temp_path = temp_file.name

#     try:
#         result = parse_cv(temp_path)
#     except Exception as e:
#         return error_response(f"Parsing error: {str(e)}", status=500)
#     finally:
#         try:
#             os.unlink(temp_path)
#         except Exception:
#             pass

#     return success_response(result, message="CV parsed successfully")


# # ============================================================
# # PARSE CV (existing resume by ID)
# # POST /api/ai/parse-cv/<resume_id>/
# # ============================================================
# @csrf_exempt
# @require_http_methods(["POST"])
# def parse_cv_by_resume_id_view(request, resume_id):
#     # Lazy import — circular dependency avoid karne ke liye
#     from apps.candidates.models import Resume

#     try:
#         resume = Resume.objects.select_related("candidate__user").get(pk=resume_id)
#     except Resume.DoesNotExist:
#         return error_response("Resume not found", status=404)

#     # Auth check — resume kis candidate ka hai
#     if not request.user.is_authenticated:
#         return error_response("Authentication required", status=401)

#     if resume.candidate.user != request.user:
#         return error_response("This resume does not belong to you", status=403)

#     if not resume.file_path:
#         return error_response("Resume file path is missing", status=404)

#     # DB mein file_path "/media/resumes/xyz.pdf" hai → absolute path banao
#     relative = resume.file_path.replace(settings.MEDIA_URL, "", 1)
#     absolute_path = os.path.join(settings.MEDIA_ROOT, relative)

#     if not os.path.exists(absolute_path):
#         return error_response(f"Resume file not found on disk: {absolute_path}", status=404)

#     try:
#         result = parse_cv(absolute_path)
#     except Exception as e:
#         return error_response(f"Parsing error: {str(e)}", status=500)

#     return success_response(result, message="CV parsed successfully")


# # Answer scoring API endpoint

# import json
# from django.http import JsonResponse
# from django.views.decorators.csrf import csrf_exempt
# from django.views.decorators.http import require_http_methods

# from apps.ai_services.services.answer_scorer import score_answer


# @csrf_exempt
# @require_http_methods(["POST"])
# def score_answer_view(request):
#     try:
#         data = json.loads(request.body)
#     except json.JSONDecodeError:
#         return JsonResponse({"error": "Invalid JSON"}, status=400)

#     question = data.get("question")
#     answer = data.get("answer")

#     if not question or not answer:
#         return JsonResponse({"error": "question and answer required"}, status=400)

#     try:
#         result = score_answer(question, answer)
#     except Exception as e:
#         return JsonResponse({"error": str(e)}, status=500)

#     return JsonResponse({
#         "success": True,
#         "message": "Answer scored",
#         "data": result
#     })
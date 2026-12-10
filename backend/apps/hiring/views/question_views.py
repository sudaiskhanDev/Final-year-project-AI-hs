from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.hiring.models import AIInterview, Question
from apps.hiring.serializers.question_serializers import QuestionSerializer


# ============================================================
# CREATE QUESTION
# POST /api/questions/create/
# ============================================================
@api_view(["POST"])
def question_create(request):

    interview_id = request.data.get("interview_id")

    if not interview_id:
        return Response({
            "success": False,
            "message": "interview_id is required",
            "data": None,
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        interview = AIInterview.objects.get(pk=interview_id)
    except (AIInterview.DoesNotExist, ValueError, TypeError):
        return Response({
            "success": False,
            "message": "Interview not found",
            "data": None,
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = QuestionSerializer(data=request.data)

    if serializer.is_valid():
        question = serializer.save(interview=interview)

        return Response({
            "success": True,
            "message": "Question created",
            "data": QuestionSerializer(question).data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# LIST QUESTIONS
# GET /api/questions/
# ============================================================
@api_view(["GET"])
def question_list(request):

    items = Question.objects.select_related(
        "interview",
        "interview__application",
        "interview__application__candidate",
        "interview__application__candidate__user",
        "interview__application__job",
    ).all()

    serializer = QuestionSerializer(items, many=True)

    return Response({
        "success": True,
        "message": "Questions fetched",
        "data": serializer.data,
    }, status=status.HTTP_200_OK)


# ============================================================
# GET ONE QUESTION
# GET /api/questions/<question_id>/
# ============================================================
@api_view(["GET"])
def question_detail(request, question_id):

    q = get_object_or_404(
        Question.objects.select_related(
            "interview__application__candidate__user",
            "interview__application__job",
        ),
        pk=question_id,
    )

    return Response({
        "success": True,
        "message": "Question fetched",
        "data": QuestionSerializer(q).data,
    }, status=status.HTTP_200_OK)


# ============================================================
# UPDATE QUESTION
# PUT / PATCH /api/questions/<question_id>/update/
# ============================================================
@api_view(["PUT", "PATCH"])
def question_update(request, question_id):

    q = get_object_or_404(Question, pk=question_id)

    serializer = QuestionSerializer(
        q,
        data=request.data,
        partial=True,
    )

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Question updated",
            "data": {"question_id": q.question_id},
        }, status=status.HTTP_200_OK)

    return Response({
        "success": False,
        "message": "Validation failed",
        "data": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# DELETE QUESTION
# DELETE /api/questions/<question_id>/delete/
# ============================================================
@api_view(["DELETE"])
def question_delete(request, question_id):

    q = get_object_or_404(Question, pk=question_id)

    q.delete()

    return Response({
        "success": True,
        "message": "Question deleted",
        "data": None,
    }, status=status.HTTP_200_OK)
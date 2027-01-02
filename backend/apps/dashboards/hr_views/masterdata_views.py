
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

# ============================================================
# MASTER DATA MODELS
# ============================================================

from apps.masterdata.models import (
    Skill,
    Qualification,
    Language,
    JobCategory,
    JobSubCategory,
)

# ============================================================
# MASTER DATA SERIALIZERS
# ============================================================

from apps.masterdata.serializers.skill_serializers import SkillSerializer
from apps.masterdata.serializers.qualification_serializers import QualificationSerializer
from apps.masterdata.serializers.language_serializers import LanguageSerializer
from apps.masterdata.serializers.job_category_serializers import JobCategorySerializer
from apps.masterdata.serializers.job_subcategory_serializers import JobSubCategorySerializer


# ============================================================
# HR AUTHORIZATION
# ============================================================

def check_hr_role(request):

    if request.user.role != "hr":
        return Response(
            {
                "success": False,
                "message": "Only HR users can manage master data.",
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    return None


# ============================================================
# SKILLS CRUD
# ============================================================

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def hr_skills_list_create(request):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    if request.method == "GET":

        skills = Skill.objects.all()
        serializer = SkillSerializer(skills, many=True)

        return Response({
            "success": True,
            "message": "Skills fetched successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    serializer = SkillSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Skill created successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed.",
        "errors": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def hr_skill_detail(request, skill_id):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    skill = get_object_or_404(Skill, pk=skill_id)

    if request.method == "GET":

        serializer = SkillSerializer(skill)

        return Response({
            "success": True,
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    if request.method in ["PUT", "PATCH"]:

        serializer = SkillSerializer(
            skill,
            data=request.data,
            partial=(request.method == "PATCH"),
        )

        if serializer.is_valid():
            serializer.save()

            return Response({
                "success": True,
                "message": "Skill updated successfully.",
                "data": serializer.data,
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "errors": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    skill.delete()

    return Response({
        "success": True,
        "message": "Skill deleted successfully.",
    }, status=status.HTTP_200_OK)


# ============================================================
# QUALIFICATIONS CRUD
# ============================================================

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def hr_qualifications_list_create(request):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    if request.method == "GET":

        qualifications = Qualification.objects.all()
        serializer = QualificationSerializer(qualifications, many=True)

        return Response({
            "success": True,
            "message": "Qualifications fetched successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    serializer = QualificationSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Qualification created successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed.",
        "errors": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def hr_qualification_detail(request, qualification_id):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    qualification = get_object_or_404(
        Qualification,
        pk=qualification_id,
    )

    if request.method == "GET":

        serializer = QualificationSerializer(qualification)

        return Response({
            "success": True,
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    if request.method in ["PUT", "PATCH"]:

        serializer = QualificationSerializer(
            qualification,
            data=request.data,
            partial=(request.method == "PATCH"),
        )

        if serializer.is_valid():
            serializer.save()

            return Response({
                "success": True,
                "message": "Qualification updated successfully.",
                "data": serializer.data,
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "errors": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    qualification.delete()

    return Response({
        "success": True,
        "message": "Qualification deleted successfully.",
    }, status=status.HTTP_200_OK)


# ============================================================
# LANGUAGES CRUD
# ============================================================

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def hr_languages_list_create(request):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    if request.method == "GET":

        languages = Language.objects.all()
        serializer = LanguageSerializer(languages, many=True)

        return Response({
            "success": True,
            "message": "Languages fetched successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    serializer = LanguageSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Language created successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed.",
        "errors": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def hr_language_detail(request, lang_id):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    language = get_object_or_404(Language, pk=lang_id)

    if request.method == "GET":

        serializer = LanguageSerializer(language)

        return Response({
            "success": True,
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    if request.method in ["PUT", "PATCH"]:

        serializer = LanguageSerializer(
            language,
            data=request.data,
            partial=(request.method == "PATCH"),
        )

        if serializer.is_valid():
            serializer.save()

            return Response({
                "success": True,
                "message": "Language updated successfully.",
                "data": serializer.data,
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "errors": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    language.delete()

    return Response({
        "success": True,
        "message": "Language deleted successfully.",
    }, status=status.HTTP_200_OK)


# ============================================================
# JOB CATEGORIES CRUD
# ============================================================

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def hr_job_categories_list_create(request):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    if request.method == "GET":

        categories = JobCategory.objects.all()
        serializer = JobCategorySerializer(categories, many=True)

        return Response({
            "success": True,
            "message": "Job categories fetched successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    serializer = JobCategorySerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Job category created successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed.",
        "errors": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def hr_job_category_detail(request, category_id):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    category = get_object_or_404(JobCategory, pk=category_id)

    if request.method == "GET":

        serializer = JobCategorySerializer(category)

        return Response({
            "success": True,
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    if request.method in ["PUT", "PATCH"]:

        serializer = JobCategorySerializer(
            category,
            data=request.data,
            partial=(request.method == "PATCH"),
        )

        if serializer.is_valid():
            serializer.save()

            return Response({
                "success": True,
                "message": "Job category updated successfully.",
                "data": serializer.data,
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "errors": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    category.delete()

    return Response({
        "success": True,
        "message": "Job category deleted successfully.",
    }, status=status.HTTP_200_OK)


# ============================================================
# JOB SUBCATEGORIES CRUD
# ============================================================

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def hr_job_subcategories_list_create(request):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    if request.method == "GET":

        subcategories = JobSubCategory.objects.select_related(
            "category"
        ).all()

        serializer = JobSubCategorySerializer(
            subcategories,
            many=True,
        )

        return Response({
            "success": True,
            "message": "Job subcategories fetched successfully.",
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    serializer = JobSubCategorySerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()

        return Response({
            "success": True,
            "message": "Job subcategory created successfully.",
            "data": serializer.data,
        }, status=status.HTTP_201_CREATED)

    return Response({
        "success": False,
        "message": "Validation failed.",
        "errors": serializer.errors,
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def hr_job_subcategory_detail(request, subcategory_id):

    permission_error = check_hr_role(request)
    if permission_error:
        return permission_error

    subcategory = get_object_or_404(
        JobSubCategory.objects.select_related("category"),
        pk=subcategory_id,
    )

    if request.method == "GET":

        serializer = JobSubCategorySerializer(subcategory)

        return Response({
            "success": True,
            "data": serializer.data,
        }, status=status.HTTP_200_OK)

    if request.method in ["PUT", "PATCH"]:

        serializer = JobSubCategorySerializer(
            subcategory,
            data=request.data,
            partial=(request.method == "PATCH"),
        )

        if serializer.is_valid():
            serializer.save()

            return Response({
                "success": True,
                "message": "Job subcategory updated successfully.",
                "data": serializer.data,
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "errors": serializer.errors,
        }, status=status.HTTP_400_BAD_REQUEST)

    subcategory.delete()

    return Response({
        "success": True,
        "message": "Job subcategory deleted successfully.",
    }, status=status.HTTP_200_OK)

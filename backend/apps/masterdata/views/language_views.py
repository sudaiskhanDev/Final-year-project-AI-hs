from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.masterdata.models import Language
from apps.masterdata.serializers.language_serializers import LanguageSerializer


# ============================================================
# LANGUAGES — LIST & CREATE
# ============================================================

@api_view(["GET", "POST"])
def language_list_create(request):

    # GET: Fetch all languages
    if request.method == "GET":

        languages = Language.objects.all()
        serializer = LanguageSerializer(
            languages,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": "Languages fetched",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    # POST: Create language
    serializer = LanguageSerializer(data=request.data)

    if serializer.is_valid():
        language = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Language created",
                "data": {
                    "lang_id": language.lang_id,
                    "language_name": language.language_name,
                },
            },
            status=status.HTTP_201_CREATED,
        )

    errors = serializer.errors

    if "language_name" in errors and any(
        "already exists" in str(error).lower()
        for error in errors["language_name"]
    ):
        return Response(
            {
                "success": False,
                "message": "Language already exists",
                "data": None,
            },
            status=status.HTTP_409_CONFLICT,
        )

    return Response(
        {
            "success": False,
            "message": "Validation failed",
            "data": errors,
        },
        status=status.HTTP_400_BAD_REQUEST,
    )


# ============================================================
# LANGUAGES — DETAIL, UPDATE & DELETE
# ============================================================

@api_view(["GET", "PUT", "PATCH", "DELETE"])
def language_detail(request, lang_id):

    try:
        language = Language.objects.get(pk=lang_id)

    except Language.DoesNotExist:
        return Response(
            {
                "success": False,
                "message": "Language not found",
                "data": None,
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    # GET: Fetch single language
    if request.method == "GET":

        serializer = LanguageSerializer(language)

        return Response(
            {
                "success": True,
                "message": "Language fetched",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    # PUT/PATCH: Update language
    if request.method in ["PUT", "PATCH"]:

        serializer = LanguageSerializer(
            language,
            data=request.data,
            partial=True,
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Language updated",
                    "data": {
                        "lang_id": language.lang_id,
                    },
                },
                status=status.HTTP_200_OK,
            )

        errors = serializer.errors

        if "language_name" in errors and any(
            "already exists" in str(error).lower()
            for error in errors["language_name"]
        ):
            return Response(
                {
                    "success": False,
                    "message": "Language name already in use",
                    "data": None,
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "success": False,
                "message": "Validation failed",
                "data": errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # DELETE: Delete language
    language.delete()

    return Response(
        {
            "success": True,
            "message": "Language deleted",
            "data": None,
        },
        status=status.HTTP_200_OK,
    )
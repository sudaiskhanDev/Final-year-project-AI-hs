from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from apps.masterdata.models import Qualification
from apps.masterdata.serializers.qualification_serializers import QualificationSerializer


# ============================================================
# QUALIFICATIONS — LIST & CREATE
# ============================================================

@api_view(["GET", "POST"])
def qualification_list_create(request):

    # GET: Fetch all qualifications
    if request.method == "GET":

        qualifications = Qualification.objects.all()
        serializer = QualificationSerializer(
            qualifications,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": "Qualifications fetched",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    # POST: Create qualification
    serializer = QualificationSerializer(data=request.data)

    if serializer.is_valid():
        qualification = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Qualification created",
                "data": {
                    "qualification_id": qualification.qualification_id,
                    "qualification_name": qualification.qualification_name,
                },
            },
            status=status.HTTP_201_CREATED,
        )

    errors = serializer.errors

    if "qualification_name" in errors and any(
        "already exists" in str(error).lower()
        for error in errors["qualification_name"]
    ):
        return Response(
            {
                "success": False,
                "message": "Qualification already exists",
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
# QUALIFICATIONS — DETAIL, UPDATE & DELETE
# ============================================================

@api_view(["GET", "PUT", "PATCH", "DELETE"])
def qualification_detail(request, qualification_id):

    try:
        qualification = Qualification.objects.get(
            pk=qualification_id
        )

    except Qualification.DoesNotExist:
        return Response(
            {
                "success": False,
                "message": "Qualification not found",
                "data": None,
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    # GET: Fetch single qualification
    if request.method == "GET":

        serializer = QualificationSerializer(qualification)

        return Response(
            {
                "success": True,
                "message": "Qualification fetched",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    # PUT/PATCH: Update qualification
    if request.method in ["PUT", "PATCH"]:

        serializer = QualificationSerializer(
            qualification,
            data=request.data,
            partial=True,
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Qualification updated",
                    "data": {
                        "qualification_id": qualification.qualification_id,
                    },
                },
                status=status.HTTP_200_OK,
            )

        errors = serializer.errors

        if "qualification_name" in errors and any(
            "already exists" in str(error).lower()
            for error in errors["qualification_name"]
        ):
            return Response(
                {
                    "success": False,
                    "message": "Qualification name already in use",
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

    # DELETE: Delete qualification
    qualification.delete()

    return Response(
        {
            "success": True,
            "message": "Qualification deleted",
            "data": None,
        },
        status=status.HTTP_200_OK,
    )
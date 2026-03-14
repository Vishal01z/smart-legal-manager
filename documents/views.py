"""
API Views for Smart Legal Document Manager.

All business logic is delegated to VersionService.
Views are responsible only for HTTP handling, serialization, and responses.
"""

import logging
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import Document, DocumentVersion
from .serializers import (
    DocumentSerializer,
    DocumentListSerializer,
    DocumentVersionSerializer,
    UpdateTitleSerializer,
    NewVersionSerializer,
    CompareVersionsSerializer,
)
from .services.version_service import VersionService
from .utils.diff_utils import compare_versions

logger = logging.getLogger(__name__)


def _get_user_or_default(user_id=None):
    """
    Helper: resolves a User from user_id.
    Falls back to the first superuser for demo purposes.
    In production, replace with request.user from auth.
    """
    if user_id:
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            pass
    return User.objects.filter(is_superuser=True).first() or User.objects.first()


# ---------------------------------------------------------------------------
# Document List + Create
# ---------------------------------------------------------------------------

class DocumentListCreateView(APIView):
    """
    GET  /api/documents/       — List all documents
    POST /api/documents/       — Create document + first version
    """

    def get(self, request):
        documents = Document.objects.prefetch_related('versions').all()
        serializer = DocumentListSerializer(documents, many=True)
        return Response({
            "count": documents.count(),
            "documents": serializer.data,
        })

    def post(self, request):
        serializer = DocumentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        title = serializer.validated_data['title']
        content = serializer.validated_data['content']
        user_id = request.data.get('created_by')
        user = _get_user_or_default(user_id)

        try:
            document = VersionService.create_document(
                title=title,
                content=content,
                user=user,
            )
            return Response(
                DocumentSerializer(document).data,
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            logger.exception("Error creating document")
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ---------------------------------------------------------------------------
# Document Detail — Add new version (PUT) or Delete (DELETE)
# ---------------------------------------------------------------------------

class DocumentDetailView(APIView):
    """
    GET    /api/documents/{id}/                      — Get document detail
    PUT    /api/documents/{id}/                      — Add new version
    DELETE /api/documents/{id}/                      — Delete document
    DELETE /api/documents/{id}/?full_delete=true     — Delete document + all versions
    """

    def get(self, request, pk):
        document = get_object_or_404(Document, pk=pk)
        serializer = DocumentSerializer(document)
        return Response(serializer.data)

    def put(self, request, pk):
        document = get_object_or_404(Document, pk=pk)
        serializer = NewVersionSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {"errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        content = serializer.validated_data['content']
        user_id = serializer.validated_data.get('created_by')
        user = _get_user_or_default(user_id)

        try:
            new_version = VersionService.create_new_version(
                document=document,
                content=content,
                user=user,
            )
            return Response(
                DocumentVersionSerializer(new_version).data,
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            logger.exception("Error creating new version")
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, pk):
        document = get_object_or_404(Document, pk=pk)
        try:
            VersionService.delete_document(document)
            return Response(
                {"message": f"Document {pk} and all its versions have been deleted."},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            logger.exception("Error deleting document")
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ---------------------------------------------------------------------------
# List Versions
# ---------------------------------------------------------------------------

class DocumentVersionListView(APIView):
    """
    GET /api/documents/{id}/versions/ — List all versions for a document
    """

    def get(self, request, pk):
        document = get_object_or_404(Document, pk=pk)
        versions = document.versions.order_by('version_number')
        serializer = DocumentVersionSerializer(versions, many=True)
        return Response({
            "document_id": pk,
            "document_title": document.title,
            "version_count": versions.count(),
            "versions": serializer.data,
        })


# ---------------------------------------------------------------------------
# Compare Versions
# ---------------------------------------------------------------------------

class DocumentCompareView(APIView):
    """
    GET /api/documents/{id}/compare/?v1=1&v2=2 — Compare two versions
    """

    def get(self, request, pk):
        document = get_object_or_404(Document, pk=pk)

        # Validate query params
        param_serializer = CompareVersionsSerializer(data=request.query_params)
        if not param_serializer.is_valid():
            return Response(
                {"errors": param_serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        v1_num = param_serializer.validated_data['v1']
        v2_num = param_serializer.validated_data['v2']

        try:
            version_1 = DocumentVersion.objects.get(
                document=document, version_number=v1_num
            )
            version_2 = DocumentVersion.objects.get(
                document=document, version_number=v2_num
            )
        except DocumentVersion.DoesNotExist:
            return Response(
                {"error": f"One or both versions (v1={v1_num}, v2={v2_num}) not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        diff = compare_versions(version_1.content, version_2.content)

        return Response({
            "document_id": pk,
            "document_title": document.title,
            "comparing": {"v1": v1_num, "v2": v2_num},
            "diff": diff,
        })


# ---------------------------------------------------------------------------
# Update Title (PATCH — no new version)
# ---------------------------------------------------------------------------

class DocumentUpdateTitleView(APIView):
    """
    PATCH /api/documents/{id}/title/ — Update title only, no new version
    """

    def patch(self, request, pk):
        document = get_object_or_404(Document, pk=pk)
        serializer = UpdateTitleSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {"errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        updated = VersionService.update_title(
            document=document,
            new_title=serializer.validated_data['title'],
        )
        return Response({
            "message": "Title updated successfully.",
            "document": DocumentSerializer(updated).data,
        })


# ---------------------------------------------------------------------------
# Delete Single Version
# ---------------------------------------------------------------------------

class DocumentVersionDeleteView(APIView):
    """
    DELETE /api/versions/{id}/ — Delete a single version
    """

    def delete(self, request, pk):
        version = get_object_or_404(DocumentVersion, pk=pk)

        try:
            VersionService.delete_version(version)
            return Response(
                {"message": f"Version {pk} deleted successfully."},
                status=status.HTTP_200_OK
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception("Error deleting version")
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
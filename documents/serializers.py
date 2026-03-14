"""
Serializers for Documents and DocumentVersions.
"""

from rest_framework import serializers
from .models import Document, DocumentVersion


class DocumentVersionSerializer(serializers.ModelSerializer):
    created_by_username = serializers.SerializerMethodField()

    class Meta:
        model = DocumentVersion
        fields = [
            'id',
            'document',
            'content',
            'version_number',
            'created_by',
            'created_by_username',
            'created_at',
        ]
        read_only_fields = ['id', 'version_number', 'created_at', 'document']

    def get_created_by_username(self, obj):
        if obj.created_by:
            return obj.created_by.username
        return None


class DocumentSerializer(serializers.ModelSerializer):
    """
    Full document serializer including latest version content.
    """
    created_by_username = serializers.SerializerMethodField()
    latest_version_number = serializers.SerializerMethodField()
    latest_content = serializers.SerializerMethodField()
    version_count = serializers.IntegerField(read_only=True)

    # Write-only fields for document creation
    content = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = Document
        fields = [
            'id',
            'title',
            'created_by',
            'created_by_username',
            'created_at',
            'updated_at',
            'version_count',
            'latest_version_number',
            'latest_content',
            # write-only
            'content',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_created_by_username(self, obj):
        if obj.created_by:
            return obj.created_by.username
        return None

    def get_latest_version_number(self, obj):
        v = obj.latest_version
        return v.version_number if v else None

    def get_latest_content(self, obj):
        v = obj.latest_version
        return v.content if v else None


class DocumentListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for list views (no content).
    """
    created_by_username = serializers.SerializerMethodField()
    version_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Document
        fields = [
            'id',
            'title',
            'created_by',
            'created_by_username',
            'version_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

    def get_created_by_username(self, obj):
        if obj.created_by:
            return obj.created_by.username
        return None


class UpdateTitleSerializer(serializers.Serializer):
    """Used for PATCH /api/documents/{id}/title/"""
    title = serializers.CharField(max_length=500, required=True)


class NewVersionSerializer(serializers.Serializer):
    """Used for PUT /api/documents/{id}/ to create a new version."""
    content = serializers.CharField(required=True)
    created_by = serializers.IntegerField(required=False, allow_null=True)


class CompareVersionsSerializer(serializers.Serializer):
    """Query params for comparison endpoint."""
    v1 = serializers.IntegerField(required=True, min_value=1)
    v2 = serializers.IntegerField(required=True, min_value=1)
"""
Admin configuration for Smart Legal Document Manager.
"""

from django.contrib import admin
from .models import Document, DocumentVersion


class DocumentVersionInline(admin.TabularInline):
    """Inline view of versions inside Document admin page."""
    model = DocumentVersion
    extra = 0
    readonly_fields = ['version_number', 'content', 'created_by', 'created_at']
    can_delete = True
    ordering = ['version_number']


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'created_by', 'version_count', 'created_at', 'updated_at']
    list_filter = ['created_at', 'created_by']
    search_fields = ['title', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [DocumentVersionInline]

    def version_count(self, obj):
        return obj.versions.count()
    version_count.short_description = 'Versions'


@admin.register(DocumentVersion)
class DocumentVersionAdmin(admin.ModelAdmin):
    list_display = ['id', 'document', 'version_number', 'created_by', 'created_at']
    list_filter = ['created_at', 'created_by']
    search_fields = ['document__title', 'created_by__username']
    readonly_fields = ['document', 'version_number', 'content', 'created_by', 'created_at']
    ordering = ['document', 'version_number']
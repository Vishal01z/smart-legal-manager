"""
Models for Smart Legal Document Manager.

Document: Core document record (title, metadata).
DocumentVersion: Immutable version snapshots of document content.
"""

from django.db import models
from django.contrib.auth.models import User


class Document(models.Model):
    """
    Represents a legal document.
    Content is NEVER stored here — stored in DocumentVersion.
    """
    title = models.CharField(max_length=500, db_index=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_documents'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Document'
        verbose_name_plural = 'Documents'

    def __str__(self):
        return f"[{self.id}] {self.title}"

    @property
    def latest_version(self):
        """Returns the most recent DocumentVersion for this document."""
        return self.versions.order_by('-version_number').first()

    @property
    def version_count(self):
        return self.versions.count()


class DocumentVersion(models.Model):
    """
    Immutable snapshot of a document's content at a point in time.
    Once created, content must NEVER be modified.
    """
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='versions'
    )
    content = models.TextField()
    version_number = models.PositiveIntegerField()
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_versions'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['version_number']
        # Enforce uniqueness: one version_number per document
        unique_together = [('document', 'version_number')]
        verbose_name = 'Document Version'
        verbose_name_plural = 'Document Versions'

    def __str__(self):
        return f"Doc [{self.document_id}] — v{self.version_number}"
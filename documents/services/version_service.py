"""
Version Service - core business logic for document version management.
"""

import logging
from django.db import transaction
from django.conf import settings

logger = logging.getLogger(__name__)


class VersionService:

    @staticmethod
    @transaction.atomic
    def create_document(title, content, user):
        from documents.models import Document, DocumentVersion

        document = Document.objects.create(
            title=title,
            created_by=user,
        )
        DocumentVersion.objects.create(
            document=document,
            content=content,
            version_number=1,
            created_by=user,
        )
        logger.info("Document created: id=%s title='%s' by=%s", document.id, document.title, user.username)
        return document

    @staticmethod
    @transaction.atomic
    def create_new_version(document, content, user):
        from documents.models import Document, DocumentVersion

        document = Document.objects.select_for_update().get(pk=document.pk)

        last_version = document.versions.order_by('-version_number').first()
        next_version_number = (last_version.version_number + 1) if last_version else 1
        old_content = last_version.content if last_version else ""

        new_version = DocumentVersion.objects.create(
            document=document,
            content=content,
            version_number=next_version_number,
            created_by=user,
        )

        logger.info("New version created: doc_id=%s version=%s by=%s",
                    document.id, next_version_number, user.username)

        VersionService._trigger_notification_if_needed(
            document=document,
            old_content=old_content,
            new_content=content,
            user=user,
            version_number=next_version_number,
        )
        return new_version

    @staticmethod
    def _trigger_notification_if_needed(document, old_content, new_content, user, version_number):
        from documents.utils.diff_utils import calculate_similarity
        from notifications.tasks import send_version_notification

        threshold = getattr(settings, 'NOTIFICATION_SIMILARITY_THRESHOLD', 0.95)
        similarity = calculate_similarity(old_content, new_content)

        logger.info("Similarity for doc_id=%s: %.4f (threshold=%.2f)",
                    document.id, similarity, threshold)

        if similarity < threshold:
            send_version_notification(
                document_id=document.id,
                document_title=document.title,
                version_number=version_number,
                username=user.username,
            )
        else:
            logger.info("Notification skipped for doc_id=%s", document.id)

    @staticmethod
    @transaction.atomic
    def update_title(document, new_title):
        document.title = new_title
        document.save(update_fields=['title', 'updated_at'])
        logger.info("Title updated: id=%s new_title='%s'", document.id, new_title)
        return document

    @staticmethod
    @transaction.atomic
    def delete_version(version):
        doc = version.document
        version_count = doc.versions.count()
        if version_count <= 1:
            raise ValueError(
                "Cannot delete the only version of a document. "
                "Use full document delete instead."
            )
        version_id = version.id
        version.delete()
        logger.info("Version deleted: version_id=%s from doc_id=%s", version_id, doc.id)
        return True

    @staticmethod
    @transaction.atomic
    def delete_document(document):
        doc_id = document.id
        doc_title = document.title
        document.delete()
        logger.info("Document deleted: id=%s title='%s'", doc_id, doc_title)
        return True
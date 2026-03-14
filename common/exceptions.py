"""
Custom exceptions for Smart Legal Document Manager.

Using typed exceptions instead of raw strings makes error handling
consistent, testable, and easy to extend with logging/alerting.
"""

from rest_framework.exceptions import APIException
from rest_framework import status


# =============================================================================
# Domain / Business Logic Exceptions
# =============================================================================

class DocumentNotFound(Exception):
    """Raised when a Document lookup fails inside the service layer."""
    def __init__(self, document_id):
        self.document_id = document_id
        super().__init__(f"Document with id={document_id} does not exist.")


class VersionNotFound(Exception):
    """Raised when a DocumentVersion lookup fails inside the service layer."""
    def __init__(self, document_id=None, version_number=None, version_id=None):
        if version_id:
            msg = f"DocumentVersion with id={version_id} does not exist."
        else:
            msg = (
                f"DocumentVersion v{version_number} for document "
                f"id={document_id} does not exist."
            )
        super().__init__(msg)


class CannotDeleteOnlyVersion(Exception):
    """
    Raised when someone tries to delete the last remaining version
    of a document. Use full document delete instead.
    """
    def __init__(self, document_id):
        super().__init__(
            f"Cannot delete the only version of document id={document_id}. "
            f"Delete the entire document instead."
        )


class DuplicateVersionError(Exception):
    """
    Raised if a race condition somehow creates a duplicate version_number.
    Should not happen under select_for_update(), but kept as a safety net.
    """
    def __init__(self, document_id, version_number):
        super().__init__(
            f"Version {version_number} already exists for document id={document_id}."
        )


class InvalidVersionComparison(Exception):
    """Raised when v1 == v2 in a compare request (no diff possible)."""
    def __init__(self, version_number):
        super().__init__(
            f"Cannot compare a version with itself (v1 == v2 == {version_number})."
        )


# =============================================================================
# DRF API Exceptions (returned as JSON HTTP error responses)
# =============================================================================

class DocumentAPIError(APIException):
    """Generic 400 error for document-related API problems."""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "An error occurred with this document request."
    default_code = "document_error"


class VersionAPIError(APIException):
    """Generic 400 error for version-related API problems."""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "An error occurred with this version request."
    default_code = "version_error"


class VersionConflict(APIException):
    """
    409 Conflict — returned when concurrent edits race.
    Only seen if select_for_update locking is bypassed.
    """
    status_code = status.HTTP_409_CONFLICT
    default_detail = "A conflicting version already exists. Please retry."
    default_code = "version_conflict"


class NotificationDeliveryError(APIException):
    """
    500 — notification backend is unreachable.
    Non-fatal: log and continue — never block the main request.
    """
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = "Notification could not be delivered."
    default_code = "notification_error"
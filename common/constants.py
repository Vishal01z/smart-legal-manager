"""
Shared constants for Smart Legal Document Manager.

Import from here instead of hardcoding values across the codebase.
"""

# ---------------------------------------------------------------------------
# Notification
# ---------------------------------------------------------------------------

# Content must differ by more than this to trigger a notification.
# 0.95 = 95% similar → no notification. Below 95% → notify.
NOTIFICATION_SIMILARITY_THRESHOLD = 0.95


# ---------------------------------------------------------------------------
# Version Control
# ---------------------------------------------------------------------------

# The version number assigned to a brand-new document's first version.
INITIAL_VERSION_NUMBER = 1


# ---------------------------------------------------------------------------
# Diff Classification
# ---------------------------------------------------------------------------

# Lines with similarity below this are treated as fully removed + added,
# not as "modified". Lines above are classified as "modified".
MODIFIED_LINE_SIMILARITY_THRESHOLD = 0.30


# ---------------------------------------------------------------------------
# API Response Keys
# ---------------------------------------------------------------------------

class ResponseKeys:
    COUNT = 'count'
    DOCUMENTS = 'documents'
    VERSIONS = 'versions'
    VERSION_COUNT = 'version_count'
    DOCUMENT_ID = 'document_id'
    DOCUMENT_TITLE = 'document_title'
    DIFF = 'diff'
    COMPARING = 'comparing'
    MESSAGE = 'message'
    ERROR = 'error'
    ERRORS = 'errors'


# ---------------------------------------------------------------------------
# HTTP Messages
# ---------------------------------------------------------------------------

class Messages:
    DOCUMENT_DELETED = "Document {doc_id} and all its versions have been deleted."
    VERSION_DELETED = "Version {version_id} deleted successfully."
    TITLE_UPDATED = "Title updated successfully."
    CANNOT_DELETE_ONLY_VERSION = (
        "Cannot delete the only version of a document. "
        "Use full document delete instead."
    )
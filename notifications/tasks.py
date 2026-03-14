import logging
import threading
from datetime import datetime

logger = logging.getLogger('notifications')


def _run_in_background(func, *args, **kwargs):
    thread = threading.Thread(target=func, args=args, kwargs=kwargs, daemon=True)
    thread.start()


def _send_notification(document_id, document_title, version_number, username):
    timestamp = datetime.now().strftime("%I:%M %p")
    message = (
        f"Document '{document_title}' (ID: {document_id}) "
        f"was updated to version {version_number} "
        f"by {username} at {timestamp}."
    )
    logger.info("NOTIFICATION: %s", message)
    print(f"NOTIFICATION: {message}")


def send_version_notification(document_id, document_title, version_number, username):
    logger.info("Scheduling notification for doc_id=%s version=%s", document_id, version_number)
    _run_in_background(
        _send_notification,
        document_id=document_id,
        document_title=document_title,
        version_number=version_number,
        username=username,
    )
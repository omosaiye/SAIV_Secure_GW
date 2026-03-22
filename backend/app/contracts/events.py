from enum import StrEnum


class AuditEventType(StrEnum):
    DOCUMENT_UPLOADED = "document.uploaded"
    DOCUMENT_PROCESSING_STARTED = "document.processing_started"
    DOCUMENT_INDEXED = "document.indexed"
    DOCUMENT_FAILED = "document.failed"
    REQUEST_SUBMITTED = "request.submitted"
    REQUEST_INSPECTION_COMPLETED = "request.inspection_completed"
    REQUEST_ROUTED = "request.routed"
    REQUEST_CONTEXT_RETRIEVED = "request.context_retrieved"
    REQUEST_SANITIZED = "request.sanitized"
    REQUEST_GENERATION_STARTED = "request.generation_started"
    REQUEST_ARTIFACT_RENDERED = "request.artifact_rendered"
    REQUEST_COMPLETED = "request.completed"
    REQUEST_FAILED = "request.failed"
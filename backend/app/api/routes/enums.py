from enum import StrEnum


class RequestStatus(StrEnum):
    ACCEPTED = "accepted"
    INSPECTING = "inspecting"
    DECISION_COMPLETE = "decision_complete"
    RETRIEVING = "retrieving"
    SANITIZING = "sanitizing"
    GENERATING = "generating"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentStatus(StrEnum):
    UPLOADED = "uploaded"
    QUEUED_FOR_PROCESSING = "queued_for_processing"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class RouteMode(StrEnum):
    LOCAL_ONLY = "local_only"
    SANITIZE_THEN_FRONTIER = "sanitize_then_frontier"
    DIRECT_FRONTIER = "direct_frontier"


class RequestedOutput(StrEnum):
    SUMMARY = "summary"
    SPREADSHEET = "spreadsheet"
    PRESENTATION = "presentation"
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
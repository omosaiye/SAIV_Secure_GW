from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from app.contracts.enums import DocumentStatus


@dataclass(slots=True)
class DocumentRecord:
    document_id: str
    workspace_id: str
    filename: str
    content_type: str
    status: DocumentStatus
    storage_path: str
    manifest_path: str
    page_index_path: str | None = None
    page_count: int | None = None
    handoff: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data

    def to_summary(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "workspace_id": self.workspace_id,
            "filename": self.filename,
            "content_type": self.content_type,
            "status": self.status.value,
            "storage_path": self.storage_path,
            "manifest_path": self.manifest_path,
            "page_index_path": self.page_index_path,
            "page_count": self.page_count,
            "handoff": self.handoff,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> DocumentRecord:
        return cls(
            document_id=payload["document_id"],
            workspace_id=payload["workspace_id"],
            filename=payload["filename"],
            content_type=payload["content_type"],
            status=DocumentStatus(payload["status"]),
            storage_path=payload["storage_path"],
            manifest_path=payload["manifest_path"],
            page_index_path=payload.get("page_index_path"),
            page_count=payload.get("page_count"),
            handoff=payload.get("handoff") or {},
            created_at=payload.get("created_at", ""),
            updated_at=payload.get("updated_at", ""),
        )

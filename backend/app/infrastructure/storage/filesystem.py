from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.contracts.enums import DocumentStatus
from app.domain.documents.models import DocumentRecord
from app.domain.pageindex.models import ExtractedPage


class FileSystemDocumentStorage:
    def __init__(self, root_path: str | Path | None = None) -> None:
        default_root = Path(__file__).resolve().parents[3] / ".data"
        configured_root = root_path or os.getenv("SAIV_STORAGE_ROOT", str(default_root))
        self._root_path = Path(configured_root).resolve()
        self._documents_path = self._root_path / "documents"
        self._audit_path = self._root_path / "audit"
        self._documents_path.mkdir(parents=True, exist_ok=True)
        self._audit_path.mkdir(parents=True, exist_ok=True)

    def create_document(
        self,
        *,
        workspace_id: str,
        filename: str,
        content_type: str,
        content: bytes,
    ) -> DocumentRecord:
        document_id = f"doc_{uuid4().hex[:12]}"
        now = self._utc_now()
        document_dir = self._document_dir(document_id)
        safe_filename = Path(filename).name or "upload.bin"
        original_path = document_dir / "original" / safe_filename
        manifest_path = document_dir / "manifest.json"
        original_path.parent.mkdir(parents=True, exist_ok=True)
        original_path.write_bytes(content)

        document = DocumentRecord(
            document_id=document_id,
            workspace_id=workspace_id,
            filename=safe_filename,
            content_type=content_type,
            status=DocumentStatus.UPLOADED,
            storage_path=str(original_path),
            manifest_path=str(manifest_path),
            created_at=now,
            updated_at=now,
        )
        self._write_json(manifest_path, document.to_dict())
        return document

    def get_document(self, document_id: str) -> DocumentRecord:
        manifest_path = self._document_dir(document_id) / "manifest.json"
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        return DocumentRecord.from_dict(payload)

    def update_document(self, document_id: str, **updates) -> DocumentRecord:
        document = self.get_document(document_id)
        for field_name, value in updates.items():
            if value is not None:
                setattr(document, field_name, value)
        document.updated_at = self._utc_now()
        self._write_json(Path(document.manifest_path), document.to_dict())
        return document

    def list_documents(self) -> list[DocumentRecord]:
        manifests = sorted(self._documents_path.glob("*/manifest.json"))
        documents = [
            DocumentRecord.from_dict(json.loads(manifest.read_text(encoding="utf-8")))
            for manifest in manifests
        ]
        return sorted(documents, key=lambda item: item.created_at, reverse=True)

    def read_document_content(self, document_id: str) -> bytes:
        document = self.get_document(document_id)
        return Path(document.storage_path).read_bytes()

    def save_pages(self, document_id: str, pages: list[ExtractedPage]) -> str:
        page_index_path = self._document_dir(document_id) / "pageindex" / "pages.json"
        payload = {
            "document_id": document_id,
            "page_count": len(pages),
            "generated_at": self._utc_now(),
            "pages": [page.to_dict() for page in pages],
        }
        self._write_json(page_index_path, payload)
        return str(page_index_path)

    def append_audit_event(
        self,
        *,
        event_type: str,
        document_id: str,
        details: dict[str, object],
    ) -> None:
        event = {
            "event_id": f"evt_{uuid4().hex[:12]}",
            "event_type": event_type,
            "document_id": document_id,
            "details": details,
            "created_at": self._utc_now(),
        }
        audit_log = self._audit_path / "events.jsonl"
        audit_log.parent.mkdir(parents=True, exist_ok=True)
        with audit_log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=True))
            handle.write("\n")

    def _document_dir(self, document_id: str) -> Path:
        return self._documents_path / document_id

    def _write_json(self, path: Path, payload: dict[str, object]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")

    def _utc_now(self) -> str:
        return datetime.now(UTC).isoformat()

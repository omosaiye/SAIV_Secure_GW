from __future__ import annotations

from fastapi import UploadFile

from app.contracts.enums import DocumentStatus
from app.contracts.events import AuditEventType
from app.domain.pageindex.service import PageIndexService
from app.infrastructure.storage.filesystem import FileSystemDocumentStorage


class DocumentServiceError(Exception):
    """Base exception for document workflow failures."""


class EmptyDocumentError(DocumentServiceError):
    """Raised when an uploaded document has no content."""


class UnsupportedDocumentError(DocumentServiceError):
    """Raised when an uploaded document cannot be processed."""


class DocumentService:
    def __init__(
        self,
        storage: FileSystemDocumentStorage,
        page_index_service: PageIndexService,
    ) -> None:
        self._storage = storage
        self._page_index_service = page_index_service

    async def upload_document(
        self,
        upload: UploadFile,
        workspace_id: str,
    ) -> dict[str, object]:
        content = await upload.read()
        if not content:
            raise EmptyDocumentError("Uploaded document is empty.")

        content_type = upload.content_type or "application/octet-stream"
        document = self._storage.create_document(
            workspace_id=workspace_id,
            filename=upload.filename or "upload.bin",
            content_type=content_type,
            content=content,
        )
        self._storage.append_audit_event(
            event_type=AuditEventType.DOCUMENT_UPLOADED,
            document_id=document.document_id,
            details={
                "workspace_id": workspace_id,
                "filename": document.filename,
                "status": DocumentStatus.UPLOADED.value,
            },
        )

        try:
            indexed_document = self._page_index_service.prepare_document(document.document_id)
        except ValueError as exc:
            self._storage.update_document(document.document_id, status=DocumentStatus.FAILED)
            self._storage.append_audit_event(
                event_type=AuditEventType.DOCUMENT_FAILED,
                document_id=document.document_id,
                details={
                    "workspace_id": workspace_id,
                    "filename": document.filename,
                    "error": str(exc),
                },
            )
            raise UnsupportedDocumentError(str(exc)) from exc
        except Exception as exc:
            self._storage.update_document(document.document_id, status=DocumentStatus.FAILED)
            self._storage.append_audit_event(
                event_type=AuditEventType.DOCUMENT_FAILED,
                document_id=document.document_id,
                details={
                    "workspace_id": workspace_id,
                    "filename": document.filename,
                    "error": str(exc),
                },
            )
            raise DocumentServiceError("Document processing failed.") from exc

        return indexed_document.to_summary()

    def list_documents(self) -> list[dict[str, object]]:
        return [document.to_summary() for document in self._storage.list_documents()]

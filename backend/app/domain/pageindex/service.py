from __future__ import annotations

from app.contracts.enums import DocumentStatus
from app.contracts.events import AuditEventType
from app.domain.pageindex.extractor import PageExtractor
from app.domain.pageindex.handoff import IndexingHandoffService
from app.infrastructure.storage.filesystem import FileSystemDocumentStorage


class PageIndexService:
    def __init__(
        self,
        storage: FileSystemDocumentStorage,
        extractor: PageExtractor,
        handoff_service: IndexingHandoffService,
    ) -> None:
        self._storage = storage
        self._extractor = extractor
        self._handoff_service = handoff_service

    def prepare_document(self, document_id: str):
        document = self._storage.get_document(document_id)
        self._storage.update_document(document_id, status=DocumentStatus.PROCESSING)
        content = self._storage.read_document_content(document_id)
        pages = self._extractor.extract_pages(
            filename=document.filename,
            content_type=document.content_type,
            content=content,
        )
        pages_path = self._storage.save_pages(document_id, pages)
        handoff = self._handoff_service.handoff(
            document_id=document_id,
            manifest_path=document.manifest_path,
            page_count=len(pages),
        )
        updated_document = self._storage.update_document(
            document_id,
            status=DocumentStatus.QUEUED_FOR_PROCESSING,
            page_index_path=pages_path,
            page_count=len(pages),
            handoff=handoff.to_dict(),
        )
        self._storage.append_audit_event(
            event_type=AuditEventType.DOCUMENT_PROCESSING_STARTED,
            document_id=document_id,
            details={
                "workspace_id": document.workspace_id,
                "filename": document.filename,
                "status": DocumentStatus.QUEUED_FOR_PROCESSING.value,
                "page_count": len(pages),
                "page_index_path": pages_path,
                "handoff": handoff.to_dict(),
            },
        )
        return updated_document

from __future__ import annotations

import os

from app.domain.pageindex.models import IndexingHandoff


class IndexingHandoffService:
    def __init__(self, dispatch_enabled: bool | None = None) -> None:
        if dispatch_enabled is None:
            dispatch_enabled = (
                os.getenv("SAIV_ENABLE_INDEX_DISPATCH", "0").lower() in {"1", "true", "yes"}
            )
        self._dispatch_enabled = dispatch_enabled

    def handoff(
        self,
        *,
        document_id: str,
        manifest_path: str,
        page_count: int,
    ) -> IndexingHandoff:
        if not self._dispatch_enabled:
            return IndexingHandoff(
                actor_name="index_document",
                accepted=True,
                delivery_status="deferred",
                details={
                    "document_id": document_id,
                    "manifest_path": manifest_path,
                    "page_count": page_count,
                    "dispatch_enabled": False,
                },
            )

        return IndexingHandoff(
            actor_name="index_document",
            accepted=True,
            delivery_status="pending_worker_wiring",
            details={
                "document_id": document_id,
                "manifest_path": manifest_path,
                "page_count": page_count,
                "dispatch_enabled": True,
            },
        )

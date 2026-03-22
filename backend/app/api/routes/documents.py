from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import text

from app.domain.documents import (
    DocumentService,
    DocumentServiceError,
    EmptyDocumentError,
    UnsupportedDocumentError,
)
from app.domain.pageindex import IndexingHandoffService, PageExtractor, PageIndexService
from app.infrastructure.db.session import SessionLocal
from app.infrastructure.storage import FileSystemDocumentStorage

router = APIRouter()


def get_document_service() -> DocumentService:
    storage = FileSystemDocumentStorage()
    page_index_service = PageIndexService(
        storage=storage,
        extractor=PageExtractor(),
        handoff_service=IndexingHandoffService(),
    )
    return DocumentService(storage=storage, page_index_service=page_index_service)


@router.get("")
def list_documents(
    document_service: DocumentService = Depends(get_document_service),
) -> dict[str, list[dict[str, object]]]:
    return {"documents": document_service.list_documents()}


@router.post("")
async def upload_document(
    file: UploadFile = File(...),
    workspace_id: str = Form("default"),
    document_service: DocumentService = Depends(get_document_service),
) -> dict[str, object]:
    try:
        document = await document_service.upload_document(file, workspace_id=workspace_id)
    except EmptyDocumentError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UnsupportedDocumentError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except DocumentServiceError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {"document": document}


@router.get("/db-check")
def db_check() -> dict[str, str]:
    with SessionLocal() as session:
        session.execute(text("SELECT 1"))
    return {"database": "ok"}

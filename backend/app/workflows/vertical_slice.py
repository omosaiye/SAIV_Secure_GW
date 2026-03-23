from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.contracts.artifacts import SummaryCitation, SummaryPayload
from app.contracts.enums import DocumentStatus, RequestStatus, RouteMode
from app.contracts.events import AuditEventType
from app.contracts.gateway import GatewayDecisionPayload
from app.contracts.requests import CreateRequestPayload
from app.domain.audit import emit_audit_event
from app.infrastructure.db.models import DocumentRecord, RequestRecord, Workspace

DEFAULT_WORKSPACE_ID = "ws_default"
DEFAULT_WORKSPACE_NAME = "Bootstrap Workspace"
DEFAULT_ROUTE_STATUS = "submitted"
LOCAL_FALLBACK_MODEL = "local-bootstrap-summary"


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def ensure_workspace(
    session: Session,
    workspace_id: str,
    *,
    name: str = DEFAULT_WORKSPACE_NAME,
) -> Workspace:
    workspace = session.get(Workspace, workspace_id)
    if workspace is None:
        workspace = Workspace(id=workspace_id, name=name, status="active")
        session.add(workspace)
        session.flush()
    return workspace


def create_document_record(
    session: Session,
    *,
    workspace_id: str = DEFAULT_WORKSPACE_ID,
    filename: str,
    content_type: str | None = None,
    source_uri: str | None = None,
) -> DocumentRecord:
    ensure_workspace(session, workspace_id)
    document = DocumentRecord(
        id=_new_id("doc"),
        workspace_id=workspace_id,
        filename=filename,
        content_type=content_type,
        status=DocumentStatus.UPLOADED.value,
        source_uri=source_uri,
        page_count=0,
        page_index=[],
    )
    session.add(document)
    emit_audit_event(
        session,
        event_type=AuditEventType.DOCUMENT_UPLOADED,
        stage="document_uploaded",
        workspace_id=workspace_id,
        document_id=document.id,
        payload={
            "filename": filename,
            "content_type": content_type,
            "source_uri": source_uri,
        },
    )
    session.flush()
    return document


def index_document_record(session: Session, document_id: str) -> DocumentRecord:
    document = session.get(DocumentRecord, document_id)
    if document is None:
        raise ValueError(f"Document {document_id} does not exist.")
    if document.status == DocumentStatus.INDEXED.value:
        return document

    document.status = DocumentStatus.PROCESSING.value
    emit_audit_event(
        session,
        event_type=AuditEventType.DOCUMENT_PROCESSING_STARTED,
        stage="document_processing",
        workspace_id=document.workspace_id,
        document_id=document.id,
        payload={"filename": document.filename},
    )

    page_index = [
        {
            "page_number": 1,
            "text": f"Bootstrap index placeholder for {document.filename}.",
        }
    ]
    document.status = DocumentStatus.INDEXED.value
    document.page_count = len(page_index)
    document.page_index = page_index
    document.error_message = None
    emit_audit_event(
        session,
        event_type=AuditEventType.DOCUMENT_INDEXED,
        stage="document_indexed",
        workspace_id=document.workspace_id,
        document_id=document.id,
        payload={"filename": document.filename, "page_count": document.page_count},
    )
    session.flush()
    return document


def submit_request_record(session: Session, payload: CreateRequestPayload) -> RequestRecord:
    ensure_workspace(session, payload.workspace_id)

    documents = _get_documents(session, payload.file_ids)
    missing_document_ids = sorted(set(payload.file_ids) - {document.id for document in documents})
    if missing_document_ids:
        raise ValueError(
            "Request references unknown documents: " + ", ".join(missing_document_ids)
        )

    request = RequestRecord(
        id=_new_id("req"),
        workspace_id=payload.workspace_id,
        prompt=payload.prompt,
        requested_output=payload.requested_output,
        status=RequestStatus.ACCEPTED.value,
        route_status=DEFAULT_ROUTE_STATUS,
        route_mode=None,
        file_ids=list(payload.file_ids),
        external_sources=[source.model_dump(mode="json") for source in payload.external_sources],
        gateway_decision={},
        artifact_payload=None,
    )
    session.add(request)
    emit_audit_event(
        session,
        event_type=AuditEventType.REQUEST_SUBMITTED,
        stage="request_submitted",
        workspace_id=request.workspace_id,
        request_id=request.id,
        payload={
            "requested_output": request.requested_output,
            "file_ids": request.file_ids,
            "external_source_count": len(request.external_sources),
        },
    )
    session.flush()
    return request


def process_request_workflow(session: Session, request_id: str) -> RequestRecord:
    request = session.get(RequestRecord, request_id)
    if request is None:
        raise ValueError(f"Request {request_id} does not exist.")

    try:
        documents = _get_documents(session, request.file_ids)
        for document in documents:
            if document.status != DocumentStatus.INDEXED.value:
                index_document_record(session, document.id)

        request.status = RequestStatus.INSPECTING.value
        request.route_status = "inspection_complete"
        emit_audit_event(
            session,
            event_type=AuditEventType.REQUEST_INSPECTION_COMPLETED,
            stage="request_inspection",
            workspace_id=request.workspace_id,
            request_id=request.id,
            payload={
                "document_count": len(documents),
                "external_source_count": len(request.external_sources),
                "requested_output": request.requested_output,
            },
        )

        decision = GatewayDecisionPayload(
            request_id=request.id,
            route=RouteMode.LOCAL_ONLY,
            reason_codes=["bootstrap_local_only", "no_frontier_path_enabled"],
            sanitization_required=False,
            local_fallback_model=LOCAL_FALLBACK_MODEL,
            approved_frontier_model=None,
        )
        request.status = RequestStatus.DECISION_COMPLETE.value
        request.route_status = "routed_local"
        request.route_mode = decision.route.value
        request.gateway_decision = decision.model_dump(mode="json")
        emit_audit_event(
            session,
            event_type=AuditEventType.REQUEST_ROUTED,
            stage="request_routed",
            workspace_id=request.workspace_id,
            request_id=request.id,
            payload=request.gateway_decision,
        )

        request.status = RequestStatus.RETRIEVING.value
        request.route_status = "context_ready"
        emit_audit_event(
            session,
            event_type=AuditEventType.REQUEST_CONTEXT_RETRIEVED,
            stage="request_context",
            workspace_id=request.workspace_id,
            request_id=request.id,
            payload={
                "document_ids": [document.id for document in documents],
                "indexed_page_count": sum(document.page_count for document in documents),
            },
        )

        request.status = RequestStatus.GENERATING.value
        request.route_status = "generating_local_summary"
        emit_audit_event(
            session,
            event_type=AuditEventType.REQUEST_GENERATION_STARTED,
            stage="request_generation",
            workspace_id=request.workspace_id,
            request_id=request.id,
            payload={"model": LOCAL_FALLBACK_MODEL, "route_mode": request.route_mode},
        )

        summary = _build_summary_payload(request, documents)
        request.status = RequestStatus.COMPLETED.value
        request.route_status = "completed"
        request.completed_at = datetime.now(UTC)
        request.artifact_payload = summary.model_dump(mode="json")
        request.error_message = None
        emit_audit_event(
            session,
            event_type=AuditEventType.REQUEST_COMPLETED,
            stage="request_completed",
            workspace_id=request.workspace_id,
            request_id=request.id,
            payload={
                "artifact_type": request.requested_output,
                "title": summary.title,
                "citation_count": len(summary.citations),
            },
        )
        session.flush()
        return request
    except Exception as exc:
        request.status = RequestStatus.FAILED.value
        request.route_status = "failed"
        request.error_message = str(exc)
        emit_audit_event(
            session,
            event_type=AuditEventType.REQUEST_FAILED,
            stage="request_failed",
            workspace_id=request.workspace_id,
            request_id=request.id,
            payload={"error": str(exc)},
        )
        session.flush()
        raise


def _get_documents(session: Session, file_ids: list[str]) -> list[DocumentRecord]:
    if not file_ids:
        return []
    statement = select(DocumentRecord).where(DocumentRecord.id.in_(file_ids))
    return list(session.scalars(statement))


def _build_summary_payload(
    request: RequestRecord,
    documents: list[DocumentRecord],
) -> SummaryPayload:
    citations: list[SummaryCitation] = []
    body_lines = [
        "Bootstrap local summary completed.",
        f"Prompt: {request.prompt}",
        f"Route mode: {request.route_mode or RouteMode.LOCAL_ONLY.value}",
        f"Documents processed: {len(documents)}",
    ]

    for document in documents[:3]:
        first_page = document.page_index[0] if document.page_index else {"page_number": 1}
        excerpt = first_page.get("text")
        citations.append(
            SummaryCitation(
                document_id=document.id,
                page_number=int(first_page.get("page_number", 1)),
                excerpt=excerpt,
            )
        )
        body_lines.append(
            f"Document {document.filename} indexed with {document.page_count} page(s)."
        )

    if not documents:
        body_lines.append("No documents were attached, so the response uses request metadata only.")

    return SummaryPayload(
        request_id=request.id,
        title=f"Local Summary for {request.id}",
        body="\n".join(body_lines),
        citations=citations,
    )

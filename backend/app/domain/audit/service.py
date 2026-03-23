from sqlalchemy import select
from uuid import uuid4

from sqlalchemy.orm import Session

from app.contracts.events import AuditEventType
from app.infrastructure.db.models import AuditEventRecord


def emit_audit_event(
    session: Session,
    *,
    event_type: AuditEventType,
    stage: str,
    payload: dict,
    workspace_id: str | None = None,
    document_id: str | None = None,
    request_id: str | None = None,
) -> AuditEventRecord:
    event = AuditEventRecord(
        id=f"audit_{uuid4().hex}",
        event_type=event_type.value,
        stage=stage,
        workspace_id=workspace_id,
        document_id=document_id,
        request_id=request_id,
        payload=payload,
    )
    session.add(event)
    return event


def list_audit_events(session: Session) -> list[AuditEventRecord]:
    statement = select(AuditEventRecord).order_by(AuditEventRecord.created_at, AuditEventRecord.id)
    return list(session.scalars(statement))

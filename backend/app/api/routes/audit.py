from collections.abc import Generator

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.domain.audit import list_audit_events as list_persisted_audit_events
from app.infrastructure.db.session import SessionLocal

router = APIRouter()


def get_session() -> Generator[Session, None, None]:
    with SessionLocal() as session:
        yield session


@router.get("")
def list_audit_events(
    session: Session = Depends(get_session),
) -> dict[str, list[dict[str, object | None]]]:
    return {
        "events": [
            {
                "id": event.id,
                "event_type": event.event_type,
                "stage": event.stage,
                "workspace_id": event.workspace_id,
                "document_id": event.document_id,
                "request_id": event.request_id,
                "payload": event.payload,
                "created_at": event.created_at.isoformat(),
            }
            for event in list_persisted_audit_events(session)
        ]
    }

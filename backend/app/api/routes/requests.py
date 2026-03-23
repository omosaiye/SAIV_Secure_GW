from fastapi import APIRouter, Depends, HTTPException, status

from app.contracts.artifacts import SummaryPayload
from app.contracts.requests import CreateRequestPayload
from app.domain.gateway.services import (
    RequestWorkflowService,
    SqlAlchemyAuditSink,
    UnsupportedRequestOutputError,
)
from app.infrastructure.db.session import SessionLocal

router = APIRouter()


def get_request_workflow_service() -> RequestWorkflowService:
    return RequestWorkflowService(audit_sink=SqlAlchemyAuditSink(SessionLocal))


@router.get("")
def list_requests() -> dict[str, list]:
    return {"requests": []}


@router.post("")
async def create_request(
    payload: CreateRequestPayload,
    request_workflow_service: RequestWorkflowService = Depends(get_request_workflow_service),
) -> SummaryPayload:
    try:
        return await request_workflow_service.process_summary_request(payload)
    except UnsupportedRequestOutputError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

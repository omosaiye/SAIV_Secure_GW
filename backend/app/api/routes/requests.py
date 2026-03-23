from fastapi import APIRouter, HTTPException, status

from app.contracts.artifacts import SummaryPayload
from app.contracts.requests import CreateRequestPayload
from app.domain.gateway.services import RequestWorkflowService, UnsupportedRequestOutputError

router = APIRouter()
request_workflow_service = RequestWorkflowService()


@router.get("")
def list_requests() -> dict[str, list]:
    return {"requests": []}


@router.post("")
async def create_request(payload: CreateRequestPayload) -> SummaryPayload:
    try:
        return await request_workflow_service.process_summary_request(payload)
    except UnsupportedRequestOutputError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

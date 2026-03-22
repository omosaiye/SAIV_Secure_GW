from fastapi import APIRouter

from app.contracts.requests import CreateRequestPayload, RequestAcceptedPayload
from app.contracts.enums import RequestStatus

router = APIRouter()


@router.get("")
def list_requests() -> dict[str, list]:
    return {"requests": []}


@router.post("")
def create_request(payload: CreateRequestPayload) -> RequestAcceptedPayload:
    return RequestAcceptedPayload(
        request_id="req_stub_001",
        status=RequestStatus.ACCEPTED,
        route_status="pending_decision",
        message="Request accepted for policy-controlled processing.",
    )
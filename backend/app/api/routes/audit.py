from fastapi import APIRouter

router = APIRouter()


@router.get("")
def list_audit_events() -> dict[str, list]:
    return {"events": []}
from fastapi import APIRouter

router = APIRouter()


@router.get("")
def list_policies() -> dict[str, list]:
    return {"policies": []}
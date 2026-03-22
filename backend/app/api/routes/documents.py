from fastapi import APIRouter
from sqlalchemy import text

from app.infrastructure.db.session import SessionLocal

router = APIRouter()


@router.get("")
def list_documents() -> dict[str, list]:
    return {"documents": []}


@router.get("/db-check")
def db_check() -> dict[str, str]:
    with SessionLocal() as session:
        session.execute(text("SELECT 1"))
    return {"database": "ok"}
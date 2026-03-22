from fastapi import FastAPI

from app.api.routes.audit import router as audit_router
from app.api.routes.documents import router as documents_router
from app.api.routes.policies import router as policies_router
from app.api.routes.requests import router as requests_router

app = FastAPI(title="SAIV AI Security Gateway", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/auth/me")
def auth_me() -> dict[str, str]:
    return {"user": "stub-user", "role": "admin"}


app.include_router(documents_router, prefix="/documents", tags=["documents"])
app.include_router(requests_router, prefix="/requests", tags=["requests"])
app.include_router(policies_router, prefix="/policies", tags=["policies"])
app.include_router(audit_router, prefix="/audit", tags=["audit"])
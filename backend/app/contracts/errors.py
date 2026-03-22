from pydantic import BaseModel


class ErrorPayload(BaseModel):
    code: str
    message: str
    details: dict | None = None
    schema_version: str = "1.0"
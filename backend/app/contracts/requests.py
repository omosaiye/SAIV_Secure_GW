from typing import Literal

from pydantic import BaseModel, Field, HttpUrl

from .enums import RequestStatus


class ExternalSourceInput(BaseModel):
    type: Literal["url"] = "url"
    value: HttpUrl


class CreateRequestPayload(BaseModel):
    workspace_id: str = Field(..., min_length=1)
    prompt: str = Field(..., min_length=1)
    file_ids: list[str] = []
    requested_output: Literal["summary", "spreadsheet", "presentation"]
    external_sources: list[ExternalSourceInput] = []
    schema_version: str = "1.0"


class RequestAcceptedPayload(BaseModel):
    request_id: str
    status: RequestStatus
    route_status: str
    message: str
    schema_version: str = "1.0"
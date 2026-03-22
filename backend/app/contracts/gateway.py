from pydantic import BaseModel

from .enums import RouteMode


class GatewayDecisionPayload(BaseModel):
    request_id: str
    route: RouteMode
    reason_codes: list[str]
    sanitization_required: bool
    sanitization_profile: str | None = None
    local_fallback_model: str
    approved_frontier_model: str | None = None
    schema_version: str = "1.0"
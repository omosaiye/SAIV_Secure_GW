from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select

from app.contracts.artifacts import SummaryPayload
from app.contracts.enums import RequestedOutput, RouteMode
from app.contracts.events import AuditEventType
from app.contracts.gateway import GatewayDecisionPayload
from app.contracts.requests import CreateRequestPayload
from app.domain.artifacts.services import SummaryArtifactService
from app.domain.inference.services import LocalSummaryInferenceService
from app.domain.sanitization.services import LocalInputSanitizationService
from app.infrastructure.db.models import AuditEventRecord as PersistedAuditEventRecord


class UnsupportedRequestOutputError(ValueError):
    pass


@dataclass(slots=True)
class AuditEventRecord:
    event_type: AuditEventType
    request_id: str
    detail: str
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(slots=True)
class RequestIntakeRecord:
    request_id: str
    workspace_id: str
    prompt: str
    file_ids: list[str]
    external_sources: list[str]
    requested_output: str


class InMemoryAuditSink:
    def __init__(self) -> None:
        self._events: list[AuditEventRecord] = []

    def emit(
        self,
        *,
        event_type: AuditEventType,
        request_id: str,
        detail: str,
        workspace_id: str | None = None,
    ) -> None:
        self._events.append(
            AuditEventRecord(event_type=event_type, request_id=request_id, detail=detail)
        )

    def list_events(self) -> list[AuditEventRecord]:
        return list(self._events)


class SqlAlchemyAuditSink:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    def emit(
        self,
        *,
        event_type: AuditEventType,
        request_id: str,
        detail: str,
        workspace_id: str | None = None,
    ) -> None:
        with self._session_factory.begin() as session:
            session.add(
                PersistedAuditEventRecord(
                    id=f"audit_{uuid4().hex}",
                    event_type=event_type.value,
                    stage=event_type.value.replace(".", "_"),
                    workspace_id=workspace_id,
                    document_id=None,
                    request_id=request_id,
                    payload={"detail": detail},
                )
            )

    def list_events(self) -> list[AuditEventRecord]:
        with self._session_factory() as session:
            statement = select(PersistedAuditEventRecord).order_by(
                PersistedAuditEventRecord.created_at,
                PersistedAuditEventRecord.id,
            )
            records = list(session.scalars(statement))
        return [
            AuditEventRecord(
                event_type=AuditEventType(record.event_type),
                request_id=record.request_id or "",
                detail=str(record.payload.get("detail", "")),
                occurred_at=record.created_at,
            )
            for record in records
        ]


class RequestIntakeService:
    def accept(self, payload: CreateRequestPayload) -> RequestIntakeRecord:
        request_id = f"req_{uuid4().hex[:12]}"

        return RequestIntakeRecord(
            request_id=request_id,
            workspace_id=payload.workspace_id,
            prompt=payload.prompt,
            file_ids=list(payload.file_ids),
            external_sources=[str(source.value) for source in payload.external_sources],
            requested_output=payload.requested_output,
        )


class DefaultGatewayDecisionService:
    local_fallback_model = LocalSummaryInferenceService.model_name

    def decide(self, *, request_id: str) -> GatewayDecisionPayload:
        return GatewayDecisionPayload(
            request_id=request_id,
            route=RouteMode.LOCAL_ONLY,
            reason_codes=[
                "bootstrap_default_local_only",
                "frontier_path_disabled",
                "no_refusal_local_fallback_enabled",
            ],
            sanitization_required=False,
            local_fallback_model=self.local_fallback_model,
            approved_frontier_model=None,
        )


class RequestWorkflowService:
    def __init__(
        self,
        *,
        intake_service: RequestIntakeService | None = None,
        decision_service: DefaultGatewayDecisionService | None = None,
        sanitization_service: LocalInputSanitizationService | None = None,
        inference_service: LocalSummaryInferenceService | None = None,
        artifact_service: SummaryArtifactService | None = None,
        audit_sink: InMemoryAuditSink | None = None,
    ) -> None:
        self._intake_service = intake_service or RequestIntakeService()
        self._decision_service = decision_service or DefaultGatewayDecisionService()
        self._sanitization_service = sanitization_service or LocalInputSanitizationService()
        self._inference_service = inference_service or LocalSummaryInferenceService()
        self._artifact_service = artifact_service or SummaryArtifactService()
        self._audit_sink = audit_sink or InMemoryAuditSink()

    async def process_summary_request(self, payload: CreateRequestPayload) -> SummaryPayload:
        if payload.requested_output != RequestedOutput.SUMMARY.value:
            raise UnsupportedRequestOutputError(
                "The bootstrap request slice currently supports requested_output='summary' only."
            )

        intake_record = self._intake_service.accept(payload)
        self._audit_sink.emit(
            event_type=AuditEventType.REQUEST_SUBMITTED,
            request_id=intake_record.request_id,
            detail="Request intake accepted for gateway evaluation.",
            workspace_id=intake_record.workspace_id,
        )

        prepared_inputs = self._sanitization_service.prepare(
            prompt=intake_record.prompt,
            file_ids=intake_record.file_ids,
            external_sources=payload.external_sources,
        )
        self._audit_sink.emit(
            event_type=AuditEventType.REQUEST_INSPECTION_COMPLETED,
            request_id=intake_record.request_id,
            detail="Bootstrap inspection completed for local-only request processing.",
            workspace_id=intake_record.workspace_id,
        )

        gateway_decision = self._decision_service.decide(request_id=intake_record.request_id)
        self._audit_sink.emit(
            event_type=AuditEventType.REQUEST_ROUTED,
            request_id=intake_record.request_id,
            detail=(
                f"Request routed to {gateway_decision.route} using "
                f"{gateway_decision.local_fallback_model}."
            ),
            workspace_id=intake_record.workspace_id,
        )

        self._audit_sink.emit(
            event_type=AuditEventType.REQUEST_GENERATION_STARTED,
            request_id=intake_record.request_id,
            detail="Local summary generation started.",
            workspace_id=intake_record.workspace_id,
        )
        summary_draft = await self._inference_service.generate_summary(
            prompt=prepared_inputs.prompt,
            workspace_id=intake_record.workspace_id,
            file_ids=prepared_inputs.file_ids,
            external_sources=prepared_inputs.external_sources,
        )

        summary_payload = self._artifact_service.render_summary(
            request_id=intake_record.request_id,
            title=summary_draft.title,
            highlights=summary_draft.highlights,
            notes=summary_draft.notes,
            citations=summary_draft.citations,
        )
        self._audit_sink.emit(
            event_type=AuditEventType.REQUEST_ARTIFACT_RENDERED,
            request_id=intake_record.request_id,
            detail="Structured summary artifact rendered.",
            workspace_id=intake_record.workspace_id,
        )
        self._audit_sink.emit(
            event_type=AuditEventType.REQUEST_COMPLETED,
            request_id=intake_record.request_id,
            detail="Bootstrap summary request completed.",
            workspace_id=intake_record.workspace_id,
        )

        return summary_payload

    def list_audit_events(self) -> list[AuditEventRecord]:
        return self._audit_sink.list_events()

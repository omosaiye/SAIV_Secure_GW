from __future__ import annotations

from dataclasses import dataclass, field

from app.contracts.artifacts import SummaryCitation


@dataclass(slots=True)
class LocalSummaryDraft:
    title: str
    highlights: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    citations: list[SummaryCitation] = field(default_factory=list)


class LocalSummaryInferenceService:
    model_name = "saiv-local-fallback-summary-v1"

    async def generate_summary(
        self,
        *,
        prompt: str,
        workspace_id: str,
        file_ids: list[str],
        external_sources: list[str],
    ) -> LocalSummaryDraft:
        subject = self._truncate(prompt, limit=72)

        highlights = [
            f"Request focus: {subject}.",
            "Routing decision: local-only fallback path selected for the bootstrap slice.",
            f"Workspace scope: {workspace_id}.",
        ]

        if file_ids:
            highlights.append(
                f"Attached document ids received: {', '.join(file_ids[:3])}."
            )
        else:
            highlights.append(
                "No document ids were attached, so the summary is based on request metadata only."
            )

        if external_sources:
            highlights.append(
                "External source URLs were captured for later allowlisted retrieval, "
                "but they are not fetched in this slice."
            )

        notes = [
            "This local summary is a bootstrap implementation and does not yet consume indexed "
            "page text from PageIndex.",
            "The fallback path always returns a structured summary response for supported "
            "summary requests.",
        ]

        citations = [
            SummaryCitation(
                document_id=file_id,
                page_number=1,
                excerpt="Bootstrap citation placeholder from request-linked document.",
            )
            for file_id in file_ids
        ]

        return LocalSummaryDraft(
            title=f"Bootstrap Summary: {subject}",
            highlights=highlights,
            notes=notes,
            citations=citations,
        )

    def _truncate(self, value: str, *, limit: int) -> str:
        normalized = " ".join(value.split()) or "Submitted request"
        if len(normalized) <= limit:
            return normalized
        return f"{normalized[: limit - 3].rstrip()}..."

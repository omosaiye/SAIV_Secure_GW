from __future__ import annotations

from app.contracts.artifacts import SummaryCitation, SummaryPayload


class SummaryArtifactService:
    def render_summary(
        self,
        *,
        request_id: str,
        title: str,
        highlights: list[str],
        notes: list[str],
        citations: list[SummaryCitation],
    ) -> SummaryPayload:
        body_lines = ["Summary"]
        body_lines.extend(f"- {highlight}" for highlight in highlights)

        if notes:
            body_lines.append("")
            body_lines.append("Notes")
            body_lines.extend(f"- {note}" for note in notes)

        return SummaryPayload(
            request_id=request_id,
            title=title,
            body="\n".join(body_lines),
            citations=citations,
        )

from __future__ import annotations

from dataclasses import dataclass, field

from app.contracts.requests import ExternalSourceInput


@dataclass(slots=True)
class PreparedLocalInputs:
    prompt: str
    file_ids: list[str] = field(default_factory=list)
    external_sources: list[str] = field(default_factory=list)


class LocalInputSanitizationService:
    """Normalize request inputs for the local-only bootstrap path."""

    def prepare(
        self,
        *,
        prompt: str,
        file_ids: list[str],
        external_sources: list[ExternalSourceInput],
    ) -> PreparedLocalInputs:
        normalized_prompt = " ".join(prompt.split()) or "Summarize the submitted request."
        normalized_file_ids = [file_id.strip() for file_id in file_ids if file_id.strip()]
        normalized_sources = list(dict.fromkeys(str(source.value) for source in external_sources))

        return PreparedLocalInputs(
            prompt=normalized_prompt,
            file_ids=normalized_file_ids,
            external_sources=normalized_sources,
        )

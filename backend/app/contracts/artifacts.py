from pydantic import BaseModel


class SummaryCitation(BaseModel):
    document_id: str
    page_number: int
    excerpt: str | None = None


class SummaryPayload(BaseModel):
    request_id: str
    title: str
    body: str
    citations: list[SummaryCitation] = []
    schema_version: str = "1.0"


class SpreadsheetColumn(BaseModel):
    name: str
    type: str


class SpreadsheetPayload(BaseModel):
    request_id: str
    title: str
    columns: list[SpreadsheetColumn]
    rows: list[dict]
    notes: list[str] = []
    schema_version: str = "1.0"


class PresentationSlide(BaseModel):
    title: str
    bullets: list[str]
    notes: str | None = None


class PresentationPayload(BaseModel):
    request_id: str
    title: str
    slides: list[PresentationSlide]
    schema_version: str = "1.0"
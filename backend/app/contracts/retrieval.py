from pydantic import BaseModel


class RetrievedPageRef(BaseModel):
    page_id: str
    document_id: str
    page_number: int
    source_type: str
    source_url: str | None = None
    section_title: str | None = None
    excerpt: str


class RetrievedContextPayload(BaseModel):
    request_id: str
    pages: list[RetrievedPageRef]
    fetched_source_ids: list[str] = []
    schema_version: str = "1.0"
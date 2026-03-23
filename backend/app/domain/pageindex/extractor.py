from __future__ import annotations

from io import BytesIO
from pathlib import Path

from app.domain.pageindex.models import ExtractedPage


class PageExtractor:
    def extract_pages(
        self,
        *,
        filename: str,
        content_type: str,
        content: bytes,
    ) -> list[ExtractedPage]:
        suffix = Path(filename).suffix.lower()

        if content_type == "application/pdf" or suffix == ".pdf":
            return self._extract_pdf_pages(content)
        if (
            content_type
            == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            or suffix == ".docx"
        ):
            return self._extract_docx_pages(content)
        if content_type.startswith("text/") or suffix in {".txt", ".md", ".csv", ".json"}:
            return self._extract_text_pages(content)

        raise ValueError(f"Unsupported document type: {content_type}")

    def _extract_pdf_pages(self, content: bytes) -> list[ExtractedPage]:
        import pymupdf

        with pymupdf.open(stream=content, filetype="pdf") as document:
            pages = []
            for index, page in enumerate(document, start=1):
                text = page.get_text("text").strip()
                pages.append(
                    ExtractedPage(
                        page_number=index,
                        text=text,
                        char_count=len(text),
                    )
                )
        return pages or [ExtractedPage(page_number=1, text="", char_count=0)]

    def _extract_docx_pages(self, content: bytes) -> list[ExtractedPage]:
        from docx import Document

        document = Document(BytesIO(content))
        text = "\n".join(
            paragraph.text.strip()
            for paragraph in document.paragraphs
            if paragraph.text and paragraph.text.strip()
        )
        return [ExtractedPage(page_number=1, text=text, char_count=len(text))]

    def _extract_text_pages(self, content: bytes) -> list[ExtractedPage]:
        text = content.decode("utf-8", errors="ignore").strip()
        page_texts = [chunk.strip() for chunk in text.split("\f")] if text else [""]
        return [
            ExtractedPage(page_number=index, text=page_text, char_count=len(page_text))
            for index, page_text in enumerate(page_texts, start=1)
        ]

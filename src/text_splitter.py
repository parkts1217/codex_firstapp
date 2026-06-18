from __future__ import annotations

from dataclasses import dataclass

from src.document_loader import DocumentPage


@dataclass(frozen=True)
class TextChunk:
    file_name: str
    page_number: int | None
    chunk_index: int
    text: str


def split_documents(
    pages: list[DocumentPage],
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> list[TextChunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size는 1 이상이어야 합니다.")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap은 0 이상이어야 합니다.")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap은 chunk_size보다 작아야 합니다.")

    chunks: list[TextChunk] = []

    for page in pages:
        clean_text = _normalize_text(page.text)
        if not clean_text:
            continue

        start = 0
        local_index = 1
        while start < len(clean_text):
            end = min(start + chunk_size, len(clean_text))
            chunk_text = clean_text[start:end].strip()

            if chunk_text:
                chunks.append(
                    TextChunk(
                        file_name=page.file_name,
                        page_number=page.page_number,
                        chunk_index=local_index,
                        text=chunk_text,
                    )
                )

            if end == len(clean_text):
                break

            start = end - chunk_overlap
            local_index += 1

    return chunks


def _normalize_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader


@dataclass(frozen=True)
class DocumentPage:
    file_name: str
    page_number: int | None
    text: str


SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf"}


def is_supported_file(file_name: str) -> bool:
    return Path(file_name).suffix.lower() in SUPPORTED_EXTENSIONS


def load_uploaded_file(file_name: str, file_bytes: bytes) -> list[DocumentPage]:
    extension = Path(file_name).suffix.lower()

    if extension in {".txt", ".md"}:
        text = _decode_text(file_bytes)
        return [DocumentPage(file_name=file_name, page_number=None, text=text)]

    if extension == ".pdf":
        return _load_pdf(file_name, file_bytes)

    supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
    raise ValueError(f"지원하지 않는 파일 형식입니다: {extension}. 지원 형식: {supported}")


def _decode_text(file_bytes: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return file_bytes.decode("utf-8", errors="replace")


def _load_pdf(file_name: str, file_bytes: bytes) -> list[DocumentPage]:
    reader = PdfReader(BytesIO(file_bytes))
    pages: list[DocumentPage] = []

    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append(
                DocumentPage(
                    file_name=file_name,
                    page_number=index,
                    text=text,
                )
            )

    return pages

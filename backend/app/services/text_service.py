import re
from pathlib import Path

from pypdf import PdfReader

from app.schemas.document import ChunkData

CHUNK_SIZE = 800
CHUNK_OVERLAP = 100


def extract_pages(stored_path: str, suffix: str) -> list[str]:
    if suffix == ".txt":
        return [Path(stored_path).read_text(encoding="utf-8", errors="replace")]
    reader = PdfReader(stored_path)
    return [page.extract_text() or "" for page in reader.pages]


def _split_recursive(text: str, size: int, overlap: int) -> list[str]:
    if len(text) <= size:
        return [text.strip()] if text.strip() else []

    target_end = size
    end = target_end
    floor = size // 2
    for separator in ("\n\n", "\n", ". ", " "):
        boundary = text.rfind(separator, floor, target_end)
        if boundary > 0:
            end = boundary + len(separator)
            break

    current = text[:end].strip()
    next_start = max(1, end - overlap)
    return ([current] if current else []) + _split_recursive(
        text[next_start:], size, overlap
    )


def chunk_pages(
    pages: list[str], size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[ChunkData]:
    """Split each page into overlapping passages while preserving page numbers."""
    chunks: list[ChunkData] = []
    for page_number, raw_text in enumerate(pages, start=1):
        text = re.sub(r"[ \t]+", " ", raw_text).strip()
        if not text:
            continue
        for index, passage in enumerate(_split_recursive(text, size, overlap)):
            chunks.append(
                ChunkData(page=page_number, chunk_index=index, content=passage)
            )
    return chunks

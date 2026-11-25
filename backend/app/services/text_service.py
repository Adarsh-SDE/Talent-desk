from pathlib import Path

from pypdf import PdfReader

from app.schemas.document import ChunkData

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150


def extract_pages(stored_path: str, suffix: str) -> list[str]:
    if suffix == ".txt":
        return [Path(stored_path).read_text(encoding="utf-8", errors="replace")]
    reader = PdfReader(stored_path)
    return [page.extract_text() or "" for page in reader.pages]


def chunk_pages(
    pages: list[str], size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[ChunkData]:
    """Split each page into overlapping passages while preserving page numbers."""
    chunks: list[ChunkData] = []
    for page_number, raw_text in enumerate(pages, start=1):
        text = " ".join(raw_text.split())
        if not text:
            continue
        start = 0
        index = 0
        while start < len(text):
            end = min(start + size, len(text))
            passage = text[start:end].strip()
            if passage:
                chunks.append(
                    ChunkData(page=page_number, chunk_index=index, content=passage)
                )
                index += 1
            if end == len(text):
                break
            start = max(start + 1, end - overlap)
    return chunks

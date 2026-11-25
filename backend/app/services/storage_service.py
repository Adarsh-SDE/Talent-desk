from pathlib import Path
from uuid import uuid4

from app.core.config import settings


def save_upload(filename: str, content: bytes, suffix: str) -> str:
    """Write an uploaded file under a generated name; return its absolute path."""
    directory = settings.upload_dir
    directory.mkdir(parents=True, exist_ok=True)
    safe_stem = Path(filename).stem[:80] or "upload"
    stored = directory / f"{uuid4().hex}-{safe_stem}{suffix}"
    stored.write_bytes(content)
    return str(stored)


def remove_file(stored_path: str) -> None:
    Path(stored_path).unlink(missing_ok=True)

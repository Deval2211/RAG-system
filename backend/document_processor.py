import os
import PyPDF2
from pathlib import Path

DOCUMENTS_DIR = Path("documents")
DOCUMENTS_DIR.mkdir(exist_ok=True)


def save_file(username: str, file_bytes: bytes, filename: str) -> str:
    user_dir = DOCUMENTS_DIR / username
    user_dir.mkdir(exist_ok=True)
    filepath = user_dir / filename
    with open(filepath, "wb") as f:
        f.write(file_bytes)
    return str(filepath)


def extract_text(filepath: str) -> list[dict]:
    """Extract text and return list of {text, page} dicts."""
    ext = Path(filepath).suffix.lower()
    chunks = []

    if ext == ".pdf":
        with open(filepath, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page_num, page in enumerate(reader.pages, start=1):
                text = page.extract_text() or ""
                if text.strip():
                    chunks.append({"text": text.strip(), "page": page_num})
    elif ext == ".txt":
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        # Split into ~500 char chunks
        for i, start in enumerate(range(0, len(text), 500)):
            chunk = text[start:start + 500].strip()
            if chunk:
                chunks.append({"text": chunk, "page": i + 1})
    return chunks


def chunk_text(pages: list[dict], chunk_size: int = 500, overlap: int = 50) -> list[dict]:
    """Further chunk large pages with overlap."""
    result = []
    for page_data in pages:
        text = page_data["text"]
        page = page_data["page"]
        if len(text) <= chunk_size:
            result.append({"text": text, "page": page, "chunk_index": 0})
        else:
            idx = 0
            chunk_num = 0
            while idx < len(text):
                chunk = text[idx:idx + chunk_size]
                result.append({"text": chunk, "page": page, "chunk_index": chunk_num})
                idx += chunk_size - overlap
                chunk_num += 1
    return result

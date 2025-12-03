# backend/services/pdf_loader.py

from pathlib import Path
from typing import Tuple, List

from pypdf import PdfReader


def load_pdf_text(pdf_path: str) -> Tuple[str, List[str]]:
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    reader = PdfReader(str(path))
    pages_text: List[str] = []

    print(f"[DEBUG] Number of pages: {len(reader.pages)}")

    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        print(f"[DEBUG] Page {i} raw length: {len(text)}") 
        cleaned = " ".join(text.split())
        pages_text.append(cleaned)

    full_text = "\n\n".join(pages_text)
    print(f"[DEBUG] Total full_text length: {len(full_text)}")
    return full_text, pages_text

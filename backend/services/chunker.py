# backend/services/chunker.py

from typing import List, Dict


def chunk_text(
    pages: List[str],
    max_chars: int = 1200,
    overlap_chars: int = 200
) -> List[Dict]:
    """
    Chunk text page by page into overlapping segments.
    Returns a list of dicts:
      {
        "id": int,          # global chunk id
        "content": str,     # chunk text
        "page": int         # 1-based page number in the PDF
      }
    """
    chunks: List[Dict] = []
    chunk_id = 0

    for page_index, page_text in enumerate(pages, start=1):
        if not page_text.strip():
            continue

        text_len = len(page_text)
        start = 0

        while start < text_len:
            end = start + max_chars
            segment = page_text[start:end].strip()
            if segment:
                chunks.append({
                    "id": chunk_id,
                    "content": segment,
                    "page": page_index,  # store page number
                })
                chunk_id += 1

            # move start with overlap
            start = end - overlap_chars
            if start < 0:
                start = 0

    return chunks

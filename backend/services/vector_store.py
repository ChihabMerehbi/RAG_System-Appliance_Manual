# backend/services/vector_store.py

from typing import List, Dict, Tuple
from pathlib import Path
import os

# Set ChromaDB env defaults before first import (avoids Pydantic validation errors)
for key in (
    "CLICKHOUSE_HOST", "CLICKHOUSE_PORT",
    "CHROMA_CLICKHOUSE_HOST", "CHROMA_CLICKHOUSE_PORT",
    "CHROMA_SERVER_HOST", "CHROMA_SERVER_HTTP_PORT", "CHROMA_SERVER_GRPC_PORT",
):
    os.environ.setdefault(key, "")

import chromadb
from chromadb.config import Settings

CHROMA_DIR = Path(__file__).resolve().parents[1] / "data" / "chroma"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)


def get_chroma_client():
    client = chromadb.PersistentClient(
        path=str(CHROMA_DIR),
        settings=Settings(
            chroma_db_impl="duckdb",
            chroma_api_impl="local",
            clickhouse_host="",
            clickhouse_port="",
            chroma_server_host="",
            chroma_server_http_port="",
            chroma_server_grpc_port="",
        ),
    )
    return client


def get_or_create_collection():
    client = get_chroma_client()
    # Single collection for all manuals; we filter on "manual_id"
    return client.get_or_create_collection(name="manual_chunks")


def add_manual_chunks(
    manual_id: str,
    chunks: List[Dict],
    embeddings: List[List[float]],
) -> None:
    """
    Add chunks for a given manual_id into Chroma.
    chunks: [{"id": int, "content": str, "page": int}, ...]
    embeddings: [vector, ...] same length as chunks
    """
    collection = get_or_create_collection()

    ids = [f"{manual_id}_chunk_{c['id']}" for c in chunks]
    documents = [c["content"] for c in chunks]
    metadatas = [
        {
            "manual_id": manual_id,
            "chunk_id": c["id"],
            "page": c.get("page"),
        }
        for c in chunks
    ]

    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )


def query_manual_chunks(
    manual_id: str,
    query_embedding: List[float],
    k: int = 5
) -> Tuple[List[str], List[Dict]]:
    """
    Query top-k chunks for a given manual_id using a query embedding.
    Returns:
      - documents: list of chunk texts
      - metadatas: corresponding metadata dicts
    """
    collection = get_or_create_collection()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        where={"manual_id": manual_id},
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    return documents, metadatas


def list_manual_ids() -> List[str]:
    """
    Return a sorted list of unique manual_ids present in the collection.
    """
    collection = get_or_create_collection()
    # get all metadatas; for this project size it's OK
    results = collection.get(include=["metadatas"])
    metadatas_lists = results.get("metadatas", [])

    manual_ids = set()
    for meta_list in metadatas_lists:
        for meta in meta_list:
            mid = meta.get("manual_id")
            if mid:
                manual_ids.add(mid)

    return sorted(manual_ids)


def manual_exists(manual_id: str) -> bool:
    """
    Check if a given manual_id has at least one chunk stored.
    """
    collection = get_or_create_collection()
    # Don't use include=["ids"]; ids are always returned by default
    results = collection.get(
        where={"manual_id": manual_id},
        limit=1,
    )
    ids_lists = results.get("ids", [])
    # ids_lists is usually a list of lists
    return bool(ids_lists and ids_lists[0])

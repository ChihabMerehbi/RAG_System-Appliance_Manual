# backend/services/ollama_client.py

import httpx
from typing import List

OLLAMA_BASE_URL = "http://localhost:11434"
EMBEDDING_MODEL = "nomic-embed-text"
CHAT_MODEL = "llama3.2"  # change if you prefer another model


async def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Call Ollama embedding API for a list of texts.
    Returns a list of embedding vectors (one per text).
    Raises a clear RuntimeError if Ollama is not reachable.
    """
    embeddings: List[List[float]] = []

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            for t in texts:
                payload = {
                    "model": EMBEDDING_MODEL,
                    "prompt": t,
                }
                resp = await client.post(f"{OLLAMA_BASE_URL}/api/embeddings", json=payload)
                resp.raise_for_status()
                data = resp.json()
                embeddings.append(data["embedding"])
    except httpx.RequestError as e:
        raise RuntimeError(
            f"Failed to reach Ollama at {OLLAMA_BASE_URL}. "
            f"Is the Ollama server running?"
        ) from e
    except httpx.HTTPStatusError as e:
        raise RuntimeError(
            f"Ollama embedding API returned an error: {e.response.text}"
        ) from e

    return embeddings


async def generate_answer(system_prompt: str, user_prompt: str) -> str:
    """
    Call Ollama chat API with system + user prompt and return the model's answer.
    Raises a clear RuntimeError if Ollama is not reachable.
    """
    payload = {
        "model": CHAT_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
    }

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            resp = await client.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
    except httpx.RequestError as e:
        raise RuntimeError(
            f"Failed to reach Ollama at {OLLAMA_BASE_URL}. "
            f"Is the Ollama server running?"
        ) from e
    except httpx.HTTPStatusError as e:
        raise RuntimeError(
            f"Ollama chat API returned an error: {e.response.text}"
        ) from e

    return data["message"]["content"]

# backend/rag_pipeline.py

import asyncio
from typing import Dict, Any, List
import re

from loguru import logger

from services.pdf_loader import load_pdf_text
from services.chunker import chunk_text
from services.vector_store import add_manual_chunks, query_manual_chunks
from services.ollama_client import embed_texts, generate_answer


async def index_manual(manual_path: str, manual_id: str) -> Dict[str, Any]:
    """
    Full pipeline:
    - Load PDF
    - Chunk text (with page numbers)
    - Embed chunks
    - Store in Chroma
    """
    logger.info(f"Indexing manual: {manual_id} from {manual_path}")

    full_text, pages = load_pdf_text(manual_path)
    chunks = chunk_text(pages)

    if not chunks:
        raise ValueError("No text extracted from manual; check the PDF.")

    logger.info(f"Created {len(chunks)} chunks. Embedding...")

    texts = [c["content"] for c in chunks]
    embeddings = await embed_texts(texts)

    logger.info("Adding to vector store...")
    add_manual_chunks(manual_id, chunks, embeddings)

    return {
        "manual_id": manual_id,
        "num_chunks": len(chunks),
        "status": "indexed",
    }


async def answer_question(
    manual_id: str,
    question: str,
    k: int = 5,
) -> Dict[str, Any]:
    """
    RAG QA:
    - Embed question
    - Retrieve top-k chunks
    - (Guard) Check if retrieved chunks are actually related
    - Build grounded prompt
    - Ask LLM
    """
    logger.info(f"Answering question for manual {manual_id}: {question}")

    # 1) Embed question and retrieve chunks
    q_emb = (await embed_texts([question]))[0]
    retrieved_docs, metadatas = query_manual_chunks(manual_id, q_emb, k=k)

    if not retrieved_docs:
        return {
            "answer": "I could not find relevant information in the manual.",
            "sources": [],
            "used_chunks": [],
        }

    # 2) SIMPLE RELEVANCE GUARD (keyword overlap)
    question_terms = [
        w for w in re.findall(r"\w+", question.lower())
        if len(w) > 3
    ]
    context_all = " ".join(retrieved_docs).lower()

    overlap = [w for w in question_terms if w in context_all]

    if not overlap:
        logger.info(
            "Relevance guard triggered: no keyword overlap between question and retrieved chunks."
        )
        return {
            "answer": (
                "The parts of the manual I found do not clearly mention this topic, "
                "so I cannot answer your question based on the manual."
            ),
            "sources": [],
            "used_chunks": [],
        }

    # 3) Build context string with page + chunk info
    context_parts: List[str] = []
    for i, (doc, meta) in enumerate(zip(retrieved_docs, metadatas), start=1):
        page = meta.get("page")
        chunk_id = meta.get("chunk_id")
        context_parts.append(
            f"Chunk {i} (manual_id={meta.get('manual_id')}, page={page}, chunk_id={chunk_id}):\n{doc}"
        )

    context_str = "\n\n".join(context_parts)

    # 4) Strong, explicit system prompt to reduce hallucinations
    system_prompt = (
        "You are a helpful assistant that answers questions based ONLY on the provided manual context.\n"
        "Carefully read the context chunks and look for relevant information.\n"
        "If you find relevant information, answer clearly and directly using ONLY that information.\n"
        "Only say 'I don't know' if NONE of the chunks contain information that helps answer the question.\n"
        "Do NOT say 'I don't know' and then still answer. Either:\n"
        "  - answer using the context, OR\n"
        "  - say you don't know if the context truly has nothing relevant.\n"
        "When possible, mention which chunk(s) you used, e.g. 'According to Chunk 3 on page 7'."
    )

    user_prompt = (
        f"User question:\n{question}\n\n"
        f"Context chunks from the manual:\n{context_str}\n\n"
        "Now provide a concise answer based ONLY on this context."
    )

    # 5) Generate raw answer
    answer = await generate_answer(system_prompt, user_prompt)

    # 6) OPTIONAL CLEANUP: remove 'I don't know... however...' contradictions
    trimmed = answer.strip()
    lower = trimmed.lower()

    if lower.startswith("i don't know") and "however" in lower:
        lines = trimmed.splitlines()
        if len(lines) > 1:
            trimmed = "\n".join(lines[1:]).lstrip()

    return {
        "answer": trimmed,
        "sources": [
            {
                "chunk_id": m.get("chunk_id"),
                "manual_id": m.get("manual_id"),
                "page": m.get("page"),
            }
            for m in metadatas
        ],
        "used_chunks": retrieved_docs,
    }


# Small convenience functions for CLI demo
def index_manual_sync(manual_path: str, manual_id: str) -> Dict[str, Any]:
    return asyncio.run(index_manual(manual_path, manual_id))


def answer_question_sync(manual_id: str, question: str, k: int = 5) -> Dict[str, Any]:
    return asyncio.run(answer_question(manual_id, question, k=k))

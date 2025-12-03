# backend/app.py

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from typing import List

from loguru import logger

from models.schemas import (
    UploadManualResponse,
    AskRequest,
    AskResponse,
    SourceChunk,
    ManualsResponse,
)
from rag_pipeline import index_manual, answer_question
from services.vector_store import list_manual_ids, manual_exists

app = FastAPI(
    title="Appliance Manual RAG API",
    description="RAG-based QA over appliance manuals (local LLM + Chroma + Ollama).",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
MANUALS_DIR = BASE_DIR / "data" / "manuals"
MANUALS_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/manuals", response_model=ManualsResponse)
async def get_manuals():
    """
    List all manual_ids that have been indexed in the vector store.
    """
    ids = list_manual_ids()
    return ManualsResponse(manual_ids=ids)


@app.post("/upload_manual", response_model=UploadManualResponse)
async def upload_manual(
    file: UploadFile = File(...),
    manual_id: str = Form(None),
):
    """
    Upload a PDF manual, save it to disk, index it into Chroma.
    If manual_id is not provided, use the filename (without extension).
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    used_manual_id = manual_id or Path(file.filename).stem

    save_path = MANUALS_DIR / file.filename
    contents = await file.read()
    save_path.write_bytes(contents)

    logger.info(f"Saved manual to {save_path}, manual_id={used_manual_id}")

    try:
        info = await index_manual(str(save_path), used_manual_id)
    except RuntimeError as e:
        # likely Ollama error
        logger.exception("Runtime error while indexing manual")
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.exception("Unexpected error while indexing manual")
        raise HTTPException(status_code=500, detail=f"Indexing failed: {e}")

    return UploadManualResponse(
        manual_id=info["manual_id"],
        filename=file.filename,
        num_chunks=info["num_chunks"],
        status=info["status"],
    )


@app.post("/ask", response_model=AskResponse)
async def ask_question(payload: AskRequest):
    """
    Ask a question about a previously indexed manual.
    """
    # Check that the manual exists in the vector store
    if not manual_exists(payload.manual_id):
        raise HTTPException(
            status_code=404,
            detail="This manual is not indexed yet. Please upload it first.",
        )

    try:
        resp = await answer_question(
            manual_id=payload.manual_id,
            question=payload.question,
            k=payload.top_k or 5,
        )
    except RuntimeError as e:
        # likely Ollama error
        logger.exception("Runtime error while answering question")
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.exception("Unexpected error while answering question")
        raise HTTPException(status_code=500, detail=f"QA failed: {e}")

    answer = resp["answer"]
    sources_raw = resp["sources"]
    used_chunks = resp["used_chunks"]

    sources: List[SourceChunk] = []
    for src, chunk_text in zip(sources_raw, used_chunks):
        preview = chunk_text[:200].replace("\n", " ")
        sources.append(
            SourceChunk(
                manual_id=src.get("manual_id", ""),
                chunk_id=src.get("chunk_id", -1),
                page=src.get("page"),
                preview=preview,
            )
        )

    return AskResponse(
        answer=answer,
        sources=sources,
    )

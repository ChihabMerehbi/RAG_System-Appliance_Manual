# backend/rag_demo.py

from pathlib import Path
import argparse
from loguru import logger

from rag_pipeline import index_manual_sync, answer_question_sync


def main():
    parser = argparse.ArgumentParser(description="RAG demo for appliance manuals")
    parser.add_argument(
        "--manual",
        type=str,
        required=True,
        help="Path to the PDF manual (relative or absolute)"
    )
    parser.add_argument(
        "--manual-id",
        type=str,
        default="demo_manual",
        help="ID to assign to this manual in the vector store"
    )
    parser.add_argument(
        "--question",
        type=str,
        help="Optional question to ask immediately after indexing"
    )

    args = parser.parse_args()
    manual_path = args.manual
    manual_id = args.manual_id

    # Ensure path exists
    if not Path(manual_path).exists():
        logger.error(f"Manual not found: {manual_path}")
        return

    # Index
    info = index_manual_sync(manual_path, manual_id)
    logger.info(f"Indexing done: {info}")

    # If question provided, ask once
    if args.question:
        resp = answer_question_sync(manual_id, args.question)
        print("\n=== ANSWER ===")
        print(resp["answer"])
        print("\n=== SOURCES ===")
        for src, chunk in zip(resp["sources"], resp["used_chunks"]):
            print(f"- manual_id={src['manual_id']}, chunk_id={src['chunk_id']}")
            print(f"  >> {chunk[:200]}...")
    else:
        # Interactive loop
        print("\nManual indexed. Ask questions (type 'exit' to quit):")
        while True:
            q = input("\nYour question: ")
            if q.strip().lower() in ("exit", "quit"):
                break
            resp = answer_question_sync(manual_id, q)
            print("\n=== ANSWER ===")
            print(resp["answer"])
            print("\n=== SOURCES ===")
            for src, chunk in zip(resp["sources"], resp["used_chunks"]):
                print(f"- manual_id={src['manual_id']}, chunk_id={src['chunk_id']}")
                print(f"  >> {chunk[:200]}...")


if __name__ == "__main__":
    main()

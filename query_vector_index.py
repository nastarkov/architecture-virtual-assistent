#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from vector_config import (
    CHUNKS_PATH,
    DEFAULT_QUERY_EXAMPLES,
    EMBEDDING_DIM,
    CHUNKING_NOTE,
    COLLECTION_NAME,
    KNOWLEDGE_BASE_DIR,
    MAX_CHUNK_TOKENS,
    MIN_CHUNK_TOKENS,
    MODEL_NAME,
    MODEL_URL,
    OVERLAP_WORDS,
    PERSIST_DIRECTORY,
    SKIP_FILES,
    TARGET_CHUNK_TOKENS,
)


EMBEDDING_REPORT_PATH = Path("embedding_report.md")


def load_collection():
    client = chromadb.PersistentClient(path=PERSIST_DIRECTORY)
    return client.get_collection(COLLECTION_NAME)


def load_model() -> SentenceTransformer:
    try:
        model = SentenceTransformer(MODEL_NAME, local_files_only=True)
    except Exception:
        model = SentenceTransformer(MODEL_NAME)
    vector = model.encode(["probe"], normalize_embeddings=True)
    if len(vector[0]) != EMBEDDING_DIM:
        raise ValueError(f"Expected embedding dim {EMBEDDING_DIM}, got {len(vector[0])}")
    return model


def run_query(collection, model: SentenceTransformer, question: str, top_k: int) -> list[dict]:
    query_embedding = model.encode([question], normalize_embeddings=True).tolist()
    initial_k = max(top_k * 5, 10)
    result = collection.query(
        query_embeddings=query_embedding,
        n_results=initial_k,
        include=["documents", "metadatas", "distances"],
    )

    rows: list[dict] = []
    for index in range(len(result["ids"][0])):
        metadata = result["metadatas"][0][index]
        distance = result["distances"][0][index]
        rows.append(
            {
                "chunk_id": result["ids"][0][index],
                "source_file": metadata["source_file"],
                "entity": metadata["entity"],
                "source_url": metadata["source_url"],
                "chunk_index": metadata["chunk_index"],
                "text": result["documents"][0][index],
                "distance": distance,
                "similarity": 1 - distance,
            }
        )
    return rerank_rows(question, rows)[:top_k]


def rerank_rows(question: str, rows: list[dict]) -> list[dict]:
    normalized_question = question.lower()
    wants_definition = normalized_question.startswith("who is") or normalized_question.startswith("what is")

    def sort_key(row: dict):
        entity_match = row["entity"].lower() in normalized_question
        definition_bonus = entity_match and wants_definition and row["chunk_index"] == 1
        return (
            0 if definition_bonus else 1,
            0 if entity_match else 1,
            row["distance"],
            row["chunk_index"],
        )

    return sorted(rows, key=sort_key)


def count_documents() -> int:
    return len([path for path in KNOWLEDGE_BASE_DIR.glob("*.md") if path.name not in SKIP_FILES])


def count_chunks() -> int:
    if not CHUNKS_PATH.exists():
        return 0
    with CHUNKS_PATH.open("r", encoding="utf-8") as handle:
        return sum(1 for _ in handle)


def write_report(results_by_query: dict[str, list[dict]]) -> None:
    lines = [
        "# Embedding Report",
        "",
        "- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`",
        f"- Model URL: {MODEL_URL}",
        f"- Embedding size: `{EMBEDDING_DIM}`",
        "- Why this model: compact local sentence-transformer with good semantic retrieval quality, fast CPU inference, and a small 384-dimensional footprint that keeps Chroma storage and query cost low for a mid-sized RAG corpus.",
        f"- Chunking policy: `{MIN_CHUNK_TOKENS}`-`{MAX_CHUNK_TOKENS}` model tokens, target `{TARGET_CHUNK_TOKENS}`, overlap `{OVERLAP_WORDS}` words",
        f"- Chunking note: {CHUNKING_NOTE}",
        f"- Documents processed: {count_documents()}",
        f"- Chunks created: {count_chunks()}",
        "- Vector database: `ChromaDB`",
        f"- Collection name: `{COLLECTION_NAME}`",
        "",
        "**Test Queries**",
    ]

    for question, rows in results_by_query.items():
        lines.append(f"- Query: `{question}`")
        if not rows:
            lines.append("- Top result: no matches returned")
            continue
        top = rows[0]
        preview = " ".join(top["text"].split())[:280]
        lines.append(
            f"- Top result: `{top['entity']}` from `{top['source_file']}` "
            f"(distance `{top['distance']:.4f}`, similarity `{top['similarity']:.4f}`)"
        )
        lines.append(f"- Source URL: {top['source_url']}")
        lines.append(f"- Chunk preview: {preview}...")

    EMBEDDING_REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def print_results(question: str, rows: list[dict]) -> None:
    print(f"\nQuestion: {question}")
    if not rows:
        print("No matches found.")
        return
    for row in rows:
        print(f"- chunk_id: {row['chunk_id']}")
        print(f"  source_file: {row['source_file']}")
        print(f"  entity: {row['entity']}")
        print(f"  source_url: {row['source_url']}")
        print(f"  distance: {row['distance']:.6f}")
        print(f"  similarity: {row['similarity']:.6f}")
        print(f"  text: {' '.join(row['text'].split())}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("questions", nargs="*", help="Questions to search in the vector index")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--write-report", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    questions = args.questions or DEFAULT_QUERY_EXAMPLES
    collection = load_collection()
    model = load_model()

    results_by_query: dict[str, list[dict]] = {}
    for question in questions:
        rows = run_query(collection, model, question, args.top_k)
        results_by_query[question] = rows
        print_results(question, rows)

    if args.write_report:
        write_report(results_by_query)
        print(f"\nReport written to {EMBEDDING_REPORT_PATH}")

    print(
        "\nSummary:\n" +
        json.dumps(
            {
                "questions": questions,
                "top_k": args.top_k,
                "collection": COLLECTION_NAME,
                "documents_processed": count_documents(),
                "chunks_created": count_chunks(),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

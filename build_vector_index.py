#!/usr/bin/env python3

from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.api.models.Collection import Collection
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer

from vector_config import (
    BATCH_SIZE,
    CHUNKS_PATH,
    CHUNKING_NOTE,
    COLLECTION_NAME,
    DEFAULT_QUERY_EXAMPLES,
    EMBEDDING_DIM,
    KNOWLEDGE_BASE_DIR,
    MAX_CHUNK_TOKENS,
    MIN_CHUNK_TOKENS,
    MIN_DOCUMENT_WORDS,
    MODEL_NAME,
    MODEL_URL,
    OVERLAP_WORDS,
    PERSIST_DIRECTORY,
    SKIP_FILES,
    TARGET_CHUNK_TOKENS,
)


@dataclass
class DocumentRecord:
    entity: str
    source_url: str
    source_file: str
    body: str


def normalize_body(entity: str, body: str) -> str:
    paragraphs = [paragraph.strip() for paragraph in body.split("\n\n") if paragraph.strip()]
    filtered: list[str] = []
    meta_phrases = [
        "redirects here",
        "for other uses, see",
        "main article:",
        "martin commented",
        "the various depictions",
        "depicted in comic books",
        "television adaptation",
        "filmed",
        "featurette",
        "cover by",
        "card game",
        "video game",
        "isbn",
    ]

    for paragraph in paragraphs:
        lowered = paragraph.lower()
        if any(phrase in lowered for phrase in meta_phrases):
            continue
        if paragraph == entity:
            continue
        if "\n" not in paragraph and len(paragraph.split()) <= 6 and not re.search(r"[.!?:]$", paragraph):
            continue
        filtered.append(paragraph)

    return "\n\n".join(filtered).strip()


def parse_document(path: Path) -> DocumentRecord | None:
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return None

    lines = raw.splitlines()
    if len(lines) < 3:
        return None

    entity_prefix = "Entity: "
    url_prefix = "Source URL: "
    if not lines[0].startswith(entity_prefix) or not lines[1].startswith(url_prefix):
        return None

    entity = lines[0][len(entity_prefix) :].strip()
    source_url = lines[1][len(url_prefix) :].strip()
    body = normalize_body(entity, "\n".join(lines[3:]).strip())
    if len(body.split()) < MIN_DOCUMENT_WORDS:
        return None

    return DocumentRecord(
        entity=entity,
        source_url=source_url,
        source_file=str(path.as_posix()),
        body=body,
    )


def split_sentences(text: str) -> list[str]:
    paragraphs = [paragraph.strip() for paragraph in text.split("\n\n") if paragraph.strip()]
    sentences: list[str] = []
    sentence_pattern = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])")
    for paragraph in paragraphs:
        parts = [part.strip() for part in sentence_pattern.split(paragraph) if part.strip()]
        if parts:
            sentences.extend(parts)
    return sentences


def split_long_sentence(sentence: str, tokenizer: AutoTokenizer) -> list[str]:
    if token_count(sentence, tokenizer) <= MAX_CHUNK_TOKENS:
        return [sentence]

    words = sentence.split()
    pieces: list[str] = []
    current: list[str] = []
    for word in words:
        candidate = " ".join(current + [word]).strip()
        if current and token_count(candidate, tokenizer) > MAX_CHUNK_TOKENS:
            pieces.append(" ".join(current).strip())
            current = [word]
        else:
            current.append(word)
    if current:
        pieces.append(" ".join(current).strip())
    return pieces


def token_count(text: str, tokenizer: AutoTokenizer) -> int:
    return len(tokenizer.encode(text, add_special_tokens=False))


def trailing_overlap(sentences: list[str], target_words: int) -> list[str]:
    overlap: list[str] = []
    words = 0
    for sentence in reversed(sentences):
        overlap.insert(0, sentence)
        words += len(sentence.split())
        if words >= target_words:
            break
    return overlap


def chunk_document(document: DocumentRecord, tokenizer: AutoTokenizer) -> list[dict]:
    prepared_sentences: list[str] = []
    for sentence in split_sentences(document.body):
        prepared_sentences.extend(split_long_sentence(sentence, tokenizer))

    if not prepared_sentences:
        return []

    chunks: list[dict] = []
    current_sentences: list[str] = []
    current_tokens = 0
    chunk_index = 1

    for sentence in prepared_sentences:
        sentence_tokens = token_count(sentence, tokenizer)
        candidate_tokens = current_tokens + sentence_tokens

        if current_sentences and candidate_tokens > MAX_CHUNK_TOKENS and current_tokens >= MIN_CHUNK_TOKENS:
            chunk_text = " ".join(current_sentences).strip()
            chunks.append(
                build_chunk_record(
                    document=document,
                    chunk_index=chunk_index,
                    text=chunk_text,
                )
            )
            chunk_index += 1
            current_sentences = trailing_overlap(current_sentences, OVERLAP_WORDS)
            current_tokens = token_count(" ".join(current_sentences), tokenizer) if current_sentences else 0

        current_sentences.append(sentence)
        current_tokens = token_count(" ".join(current_sentences), tokenizer)

        if current_tokens >= TARGET_CHUNK_TOKENS and current_tokens <= MAX_CHUNK_TOKENS:
            chunk_text = " ".join(current_sentences).strip()
            chunks.append(
                build_chunk_record(
                    document=document,
                    chunk_index=chunk_index,
                    text=chunk_text,
                )
            )
            chunk_index += 1
            current_sentences = trailing_overlap(current_sentences, OVERLAP_WORDS)
            current_tokens = token_count(" ".join(current_sentences), tokenizer) if current_sentences else 0

    if current_sentences:
        chunk_text = " ".join(current_sentences).strip()
        if chunk_text:
            chunks.append(
                build_chunk_record(
                    document=document,
                    chunk_index=chunk_index,
                    text=chunk_text,
                )
            )
    return deduplicate_terminal_chunks(chunks)


def deduplicate_terminal_chunks(chunks: list[dict]) -> list[dict]:
    if len(chunks) < 2:
        return chunks
    unique_chunks = [chunks[0]]
    for chunk in chunks[1:]:
        if chunk["text"] == unique_chunks[-1]["text"]:
            continue
        unique_chunks.append(chunk)
    return unique_chunks


def build_chunk_record(document: DocumentRecord, chunk_index: int, text: str) -> dict:
    slug = Path(document.source_file).stem
    chunk_id = f"{slug}_{chunk_index:03d}"
    return {
        "chunk_id": chunk_id,
        "source_file": document.source_file,
        "entity": document.entity,
        "source_url": document.source_url,
        "chunk_index": chunk_index,
        "text": text,
    }


def load_documents() -> list[DocumentRecord]:
    documents: list[DocumentRecord] = []
    for path in sorted(KNOWLEDGE_BASE_DIR.glob("*.md")):
        if path.name in SKIP_FILES:
            continue
        record = parse_document(path)
        if record is not None:
            documents.append(record)
    return documents


def write_chunks_jsonl(chunks: list[dict]) -> None:
    with CHUNKS_PATH.open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False) + "\n")


def load_model() -> SentenceTransformer:
    try:
        model = SentenceTransformer(MODEL_NAME, local_files_only=True)
    except Exception:
        model = SentenceTransformer(MODEL_NAME)
    test_vector = model.encode(["test"], normalize_embeddings=True)
    if len(test_vector[0]) != EMBEDDING_DIM:
        raise ValueError(f"Expected embedding dim {EMBEDDING_DIM}, got {len(test_vector[0])}")
    return model


def load_tokenizer() -> AutoTokenizer:
    try:
        return AutoTokenizer.from_pretrained(MODEL_NAME, local_files_only=True)
    except Exception:
        return AutoTokenizer.from_pretrained(MODEL_NAME)


def create_collection() -> Collection:
    persist_path = Path(PERSIST_DIRECTORY)
    persist_path.mkdir(exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_path))
    existing = {collection.name for collection in client.list_collections()}
    if COLLECTION_NAME in existing:
        client.delete_collection(COLLECTION_NAME)
    return client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def index_chunks(collection: Collection, model: SentenceTransformer, chunks: list[dict]) -> None:
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        texts = [chunk["text"] for chunk in batch]
        embeddings = model.encode(texts, normalize_embeddings=True).tolist()
        for vector in embeddings:
            if len(vector) != EMBEDDING_DIM:
                raise ValueError(f"Expected embedding dim {EMBEDDING_DIM}, got {len(vector)}")
        collection.add(
            ids=[chunk["chunk_id"] for chunk in batch],
            documents=texts,
            embeddings=embeddings,
            metadatas=[
                {
                    "chunk_id": chunk["chunk_id"],
                    "source_file": chunk["source_file"],
                    "entity": chunk["entity"],
                    "source_url": chunk["source_url"],
                    "chunk_index": chunk["chunk_index"],
                }
                for chunk in batch
            ],
        )


def reset_outputs() -> None:
    if CHUNKS_PATH.exists():
        CHUNKS_PATH.unlink()
    if Path(PERSIST_DIRECTORY).exists():
        shutil.rmtree(PERSIST_DIRECTORY)


def main() -> None:
    reset_outputs()
    tokenizer = load_tokenizer()
    documents = load_documents()
    chunks: list[dict] = []
    for document in documents:
        chunks.extend(chunk_document(document, tokenizer))

    write_chunks_jsonl(chunks)

    model = load_model()
    collection = create_collection()
    index_chunks(collection, model, chunks)

    summary = {
        "model_name": MODEL_NAME,
        "model_url": MODEL_URL,
        "embedding_dim": EMBEDDING_DIM,
        "documents_processed": len(documents),
        "chunks_created": len(chunks),
        "chunking": {
            "min_tokens": MIN_CHUNK_TOKENS,
            "target_tokens": TARGET_CHUNK_TOKENS,
            "max_tokens": MAX_CHUNK_TOKENS,
            "overlap_words": OVERLAP_WORDS,
            "note": CHUNKING_NOTE,
        },
        "vector_database": "ChromaDB",
        "collection_name": COLLECTION_NAME,
        "persist_directory": PERSIST_DIRECTORY,
        "skipped_files": sorted(SKIP_FILES),
        "default_queries": DEFAULT_QUERY_EXAMPLES,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

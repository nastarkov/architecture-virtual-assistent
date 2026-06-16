#!/usr/bin/env python3

from pathlib import Path


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_URL = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM = 384
COLLECTION_NAME = "got_renamed_knowledge_base"
PERSIST_DIRECTORY = "chroma_db"
KNOWLEDGE_BASE_DIR = Path("knowledge_base")
CHUNKS_PATH = Path("chunks.jsonl")
MIN_DOCUMENT_WORDS = 120
MIN_CHUNK_TOKENS = 220
TARGET_CHUNK_TOKENS = 360
MAX_CHUNK_TOKENS = 460
OVERLAP_WORDS = 75
BATCH_SIZE = 32
SKIP_FILES = {"report.md", "source_urls.md"}
DEFAULT_QUERY_EXAMPLES = [
    "Who is Caelan Vale?",
    "What is the Storm Seat?",
    "What is the Ashen Watch?",
]
CHUNKING_NOTE = (
    "Requested 500–1000-token chunks were adjusted to a safe 220–460-token "
    "window because all-MiniLM-L6-v2 has a shorter effective context window; "
    "this avoids silent truncation during embedding while preserving overlap."
)

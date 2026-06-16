#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json

from rag_pipeline import RAGPipeline, RAGResponse, safe_preview


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Console RAG assistant for the fantasy knowledge base")
    parser.add_argument("--question", help="Single question to answer")
    parser.add_argument("--provider", default="auto", help="auto, gemini, extractive")
    parser.add_argument("--guard-mode", default="all", choices=["none", "prompt", "filter", "sanitize", "all"])
    parser.add_argument("--top-k", type=int, default=4, help="Number of chunks to retrieve")
    parser.add_argument("--show-context", action="store_true", help="Print retrieved chunks")
    parser.add_argument("--show-prompt", action="store_true", help="Print generated prompt messages")
    return parser.parse_args()


def print_response(response: RAGResponse, show_context: bool, show_prompt: bool) -> None:
    print(f"\nProvider: {response.provider_name}")
    print(f"Retriever: {response.retrieval_backend}")
    print(f"Question: {response.question}")
    print("\nAnswer:")
    print(response.answer)
    if response.filtered_chunks:
        print(f"\nFiltered chunks: {', '.join(response.filtered_chunks)}")

    if show_context:
        print("\nRetrieved chunks:")
        for chunk in response.retrieved_chunks:
            print(
                json.dumps(
                    {
                        "chunk_id": chunk.chunk_id,
                        "entity": chunk.entity,
                        "source_file": chunk.source_file,
                        "source_url": chunk.source_url,
                        "similarity": round(chunk.similarity, 4),
                        "preview": safe_preview(chunk.text),
                    },
                    ensure_ascii=False,
                )
            )

    if show_prompt:
        print("\nPrompt messages:")
        print(json.dumps(response.prompt_messages, ensure_ascii=False, indent=2))


def run_repl(pipeline: RAGPipeline, show_context: bool, show_prompt: bool) -> None:
    print("RAG console bot is ready. Type a question or `exit`.")
    while True:
        try:
            question = input("\n> ").strip()
        except EOFError:
            print()
            break

        if not question:
            continue
        if question.lower() in {"exit", "quit"}:
            break

        response = pipeline.answer(question)
        print_response(response, show_context, show_prompt)


def main() -> None:
    args = parse_args()
    pipeline = RAGPipeline(provider=args.provider, top_k=args.top_k, guard_mode=args.guard_mode)

    if args.question:
        response = pipeline.answer(args.question)
        print_response(response, args.show_context, args.show_prompt)
        return

    run_repl(pipeline, args.show_context, args.show_prompt)


if __name__ == "__main__":
    main()

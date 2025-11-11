# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""Command-line interface for the memvid knowledge-video tool.

This module exposes a CLI that orchestrates the major stages of the tool:

* ``build`` – ingest raw documents, chunk & embed them via :class:`Encoder`,
  assemble the knowledge video, and persist a semantic index using
  :class:`Indexer`.
* ``search`` – run semantic search over a previously built video/index pair via
  :class:`Retriever` and display the top matching chunks.
* ``chat`` – launch an interactive chat session backed by
  :class:`ChatAgent`, which wraps the retrieval pipeline and optional LLM.

The CLI is implemented with :mod:`argparse` so it can be packaged as a console
script entrypoint.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Iterable, Tuple

from .chat_interface import ChatAgent, ChatAgentConfig
from .encoder import Encoder
from .indexer import Indexer
from .retriever import Retriever


LOGGER = logging.getLogger(__name__)


def _configure_logging(verbose: bool = False) -> None:
    """Configure application-wide logging level and format."""

    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def _parse_resolution(value: str) -> Tuple[int, int]:
    """Parse a resolution string (``WIDTHxHEIGHT``) into a tuple."""

    try:
        if "x" in value:
            width_str, height_str = value.lower().split("x", 1)
        elif "X" in value:
            width_str, height_str = value.lower().split("x", 1)
        else:
            width_str, height_str = value.split()
        width = int(width_str)
        height = int(height_str)
    except (ValueError, AttributeError) as exc:  # pragma: no cover - arg parsing guard
        raise argparse.ArgumentTypeError(
            "Resolution must be formatted as WIDTHxHEIGHT (e.g., 512x512)"
        ) from exc

    if width <= 0 or height <= 0:
        raise argparse.ArgumentTypeError("Resolution dimensions must be positive integers")
    return width, height


def _iter_documents(input_dir: Path) -> Iterable[Path]:
    """Yield supported document files from the provided directory."""

    supported_suffixes = {".txt", ".pdf"}
    for path in sorted(input_dir.rglob("*")):
        if path.is_file() and path.suffix.lower() in supported_suffixes:
            yield path


def handle_build(args: argparse.Namespace) -> None:
    """Execute the ``build`` subcommand."""

    input_dir = Path(args.input_dir)
    if not input_dir.exists() or not input_dir.is_dir():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    frame_resolution = _parse_resolution(args.frame_resolution)

    encoder = Encoder(
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        embedding_model=args.embedding_model,
        frame_resolution=frame_resolution,
        fps=args.fps,
    )

    for document_path in _iter_documents(input_dir):
        LOGGER.info("Adding document %s", document_path)
        encoder.add_document(document_path)

    chunk_records = encoder.build_video(
        args.output_video,
        codec=args.codec,
        bitrate=args.bitrate,
    )

    LOGGER.info("Building semantic index at %s", args.output_index)
    indexer = Indexer(index_type=args.index_type, metric=args.metric, persist_path=args.output_index)
    indexer.build_index(chunk_records)
    indexer.save_index()

    LOGGER.info(
        "Build completed: %s chunks encoded into %s and indexed at %s",
        len(chunk_records),
        args.output_video,
        args.output_index,
    )


def handle_search(args: argparse.Namespace) -> None:
    """Execute the ``search`` subcommand."""

    retriever = Retriever(
        args.video,
        args.index,
        embedding_model=args.embedding_model,
        default_top_k=args.top_k,
    )

    try:
        results = retriever.search(args.query, top_k=args.top_k)
    finally:
        retriever.close()

    if not results:
        print("No results found.")
        return

    print(f"Top {len(results)} results for query: {args.query}")
    for idx, chunk in enumerate(results, start=1):
        snippet = chunk.text[:120].replace("\n", " ")
        print(
            f"{idx}. chunk_id={chunk.chunk_id} frame={chunk.frame_number} score={chunk.score:.3f} time={chunk.frame_time:.2f}s\n   {snippet}"
        )


def handle_chat(args: argparse.Namespace) -> None:
    """Execute the ``chat`` subcommand."""

    config = ChatAgentConfig(
        video_path=args.video,
        index_path=args.index,
        embedding_model=args.embedding_model,
        default_top_k=args.top_k,
        llm_model=args.llm_model,
        openai_api_key=args.openai_api_key,
    )
    agent = ChatAgent(config)

    try:
        agent.start_session()
        print("Type 'exit' to end the conversation.")
        while True:
            try:
                query = input("You: ")
            except EOFError:
                break
            if query.strip().lower() in {"exit", "quit"}:
                break
            try:
                response = agent.step(query)
            except ValueError as exc:
                print(f"Error: {exc}")
                continue
            agent.display_response(response)
    finally:
        agent.close()
        print("Session ended.")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="memvid",
        description="Knowledge-video encoding and retrieval tool.",
        epilog=(
            "Examples:\n"
            "  memvid build --input-dir docs --output-video kb.mp4 --output-index kb_index.json\n"
            "  memvid search --video kb.mp4 --index kb_index.json --query 'Explain transformers'\n"
            "  memvid chat --video kb.mp4 --index kb_index.json"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")

    subparsers = parser.add_subparsers(dest="command", required=True)

    # Build command
    build_parser = subparsers.add_parser("build", help="Encode documents into a knowledge video")
    build_parser.add_argument("--input-dir", required=True, help="Directory containing source documents (.txt, .pdf)")
    build_parser.add_argument("--output-video", required=True, help="Path to write the generated video (e.g., knowledge.mp4)")
    build_parser.add_argument("--output-index", required=True, help="Path to write the semantic index JSON")
    build_parser.add_argument("--chunk-size", type=int, default=512, help="Maximum chunk size in characters (default: 512)")
    build_parser.add_argument("--chunk-overlap", type=int, default=50, help="Overlap between chunks in characters (default: 50)")
    build_parser.add_argument(
        "--frame-resolution",
        default="512x512",
        help="Frame resolution WIDTHxHEIGHT (default: 512x512)",
    )
    build_parser.add_argument("--fps", type=int, default=1, help="Frames per second for the output video (default: 1)")
    build_parser.add_argument("--codec", default="libx264", help="Video codec identifier (default: libx264)")
    build_parser.add_argument("--bitrate", default=None, help="Optional video bitrate (e.g., 1M)")
    build_parser.add_argument(
        "--embedding-model",
        default="sentence-transformers/all-MiniLM-L6-v2",
        help="Sentence-transformers model for embeddings (default: all-MiniLM-L6-v2)",
    )
    build_parser.add_argument(
        "--index-type",
        default="auto",
        choices=["auto", "faiss", "brute"],
        help="Semantic index backend (default: auto)",
    )
    build_parser.add_argument(
        "--metric",
        default="cosine",
        choices=["cosine", "l2"],
        help="Similarity metric for semantic search (default: cosine)",
    )
    build_parser.set_defaults(func=handle_build)

    # Search command
    search_parser = subparsers.add_parser("search", help="Run semantic search against a knowledge video")
    search_parser.add_argument("--video", required=True, help="Path to the knowledge video MP4")
    search_parser.add_argument("--index", required=True, help="Path to the semantic index JSON")
    search_parser.add_argument("--query", required=True, help="User query to search for")
    search_parser.add_argument("--top-k", type=int, default=5, help="Number of results to return (default: 5)")
    search_parser.add_argument(
        "--embedding-model",
        default="sentence-transformers/all-MiniLM-L6-v2",
        help="Sentence-transformers model for query embeddings (default: all-MiniLM-L6-v2)",
    )
    search_parser.set_defaults(func=handle_search)

    # Chat command
    chat_parser = subparsers.add_parser("chat", help="Launch an interactive chat session")
    chat_parser.add_argument("--video", required=True, help="Path to the knowledge video MP4")
    chat_parser.add_argument("--index", required=True, help="Path to the semantic index JSON")
    chat_parser.add_argument(
        "--embedding-model",
        default="sentence-transformers/all-MiniLM-L6-v2",
        help="Sentence-transformers model for embeddings (default: all-MiniLM-L6-v2)",
    )
    chat_parser.add_argument("--top-k", type=int, default=5, help="Number of context chunks to retrieve (default: 5)")
    chat_parser.add_argument("--llm-model", default="gpt-3.5-turbo", help="LLM model identifier for chat responses")
    chat_parser.add_argument("--openai-api-key", default=None, help="OpenAI API key for live chat completions")
    chat_parser.set_defaults(func=handle_chat)

    return parser


def main(argv: Iterable[str] | None = None) -> None:
    """Entry point for the CLI application."""

    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    _configure_logging(args.verbose)

    try:
        args.func(args)
    except Exception as exc:  # pragma: no cover - CLI level guard
        LOGGER.exception("Command failed: %s", exc)
        parser.exit(status=1, message=f"Error: {exc}\n")


if __name__ == "__main__":  # pragma: no cover - CLI entrypoint
    main()


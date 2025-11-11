# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""Example script demonstrating the memvid_tool workflow."""
from __future__ import annotations

import logging
from pathlib import Path

from memvid_tool.encoder import Encoder
from memvid_tool.indexer import Indexer
from memvid_tool.retriever import Retriever


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def main() -> None:
    base_dir = Path("example_outputs")
    base_dir.mkdir(parents=True, exist_ok=True)

    video_path = base_dir / "knowledge.mp4"
    encoder_index_path = base_dir / "encoder_index.json"
    retrieval_index_path = base_dir / "retrieval_index.json"

    encoder = Encoder(chunk_size=256, chunk_overlap=32, fps=1)
    encoder.add_text(
        "Python is a versatile programming language used for scripting, automation, and data science.",
        metadata={"source": "inline-notes"},
    )
    encoder.add_text(
        "Java emphasizes portability across platforms thanks to the Java Virtual Machine.",
        metadata={"source": "inline-notes"},
    )

    chunk_records = encoder.build_video(video_path, index_output_path=encoder_index_path)

    indexer = Indexer(index_type="auto", persist_path=retrieval_index_path)
    indexer.build_index(chunk_records)
    indexer.save_index()

    retriever = Retriever(video_path, retrieval_index_path, default_top_k=2)
    try:
        query = "What is Python used for?"
        results = retriever.search(query, top_k=2)
        print(f"Top results for query: '{query}'")
        for result in results:
            print(f"- Score={result.score:.3f} Source={result.metadata.get('source')} Text={result.text[:80]}...")
    finally:
        retriever.close()


if __name__ == "__main__":
    main()

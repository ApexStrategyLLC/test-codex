# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""Integration-style tests for semantic retrieval."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import numpy as np
import pytest

from memvid_tool.encoder import Encoder
from memvid_tool.indexer import Indexer
import memvid_tool.retriever as retriever_module
from memvid_tool.retriever import Retriever


class _DummyVideoClip:
    """VideoFileClip replacement serving in-memory frames."""

    def __init__(self, frames: List[np.ndarray], fps: int) -> None:
        self._frames = frames
        self.fps = fps

    def get_frame(self, timestamp: float) -> np.ndarray:
        index = min(int(round(timestamp * self.fps)), len(self._frames) - 1)
        return self._frames[index]

    def close(self) -> None:  # pragma: no cover - trivial cleanup
        pass


@pytest.fixture(autouse=True)
def patch_video_file_clip(monkeypatch: pytest.MonkeyPatch) -> Dict[str, List[np.ndarray]]:
    """Provide a shared frame registry for VideoFileClip stubbing."""

    frames_by_path: Dict[str, List[np.ndarray]] = {}

    def _factory(path: str) -> _DummyVideoClip:
        return _DummyVideoClip(frames_by_path[path], fps=1)

    monkeypatch.setattr(retriever_module, "VideoFileClip", _factory)
    return frames_by_path


def test_retrieval_returns_expected_chunk(tmp_path: Path, patch_video_file_clip) -> None:
    """A simple query should return the chunk mentioning the target keyword."""

    # Prepare encoder artifacts and frames.
    encoder = Encoder(chunk_size=256, chunk_overlap=0, fps=1)
    encoder.add_text("Python is a popular programming language for data science.", metadata={"source": "notes.txt"})

    chunks, metadatas = encoder._collect_chunks()
    embeddings = encoder._embed_chunks(chunks)
    records = encoder._create_chunk_records(chunks, metadatas, embeddings)
    frames = encoder._generate_frames(records)

    # Persist index for retriever usage.
    indexer = Indexer(index_type="brute")
    indexer.build_index(records)
    index_path = tmp_path / "index.json"
    indexer.save_index(index_path)

    # Prepare stubbed video frames.
    video_path = tmp_path / "knowledge.mp4"
    video_path.write_bytes(b"stub-video")
    frame_registry = patch_video_file_clip
    frame_registry[str(video_path)] = frames

    retriever = Retriever(video_path, index_path, default_top_k=1)
    try:
        results = retriever.search("What is Python used for?", top_k=1)
    finally:
        retriever.close()

    assert results, "Expected at least one retrieval result"
    top = results[0]
    assert "python" in top.text.lower()
    assert top.metadata["source"] == "notes.txt"

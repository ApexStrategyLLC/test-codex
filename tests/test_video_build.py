# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""Tests covering the encoder video assembly pipeline."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from memvid_tool.encoder import Encoder


def test_build_video_creates_index(tmp_path: Path) -> None:
    """Building a video should emit chunk records and a JSON index file."""

    encoder = Encoder(chunk_size=32, chunk_overlap=4, fps=2)
    encoder.add_text("Python enables rapid experimentation and readability.", metadata={"source": "unit"})

    video_path = tmp_path / "knowledge.mp4"
    index_path = tmp_path / "knowledge_index.json"

    records = encoder.build_video(video_path, index_output_path=index_path)

    assert video_path.exists()
    assert index_path.exists()
    assert records, "Encoder should return chunk records"

    payload = json.loads(index_path.read_text())
    assert len(payload["chunks"]) == len(records)
    assert payload["frame_rate"] == encoder.fps
    assert payload["frame_resolution"] == list(encoder.frame_resolution)

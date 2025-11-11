# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""Tests for the chunking logic in :mod:`memvid_tool.encoder`."""
from __future__ import annotations

from typing import List

import pytest

from memvid_tool.encoder import Encoder


@pytest.mark.parametrize(
    "chunk_size,chunk_overlap",
    [
        (10, 2),
        (16, 4),
    ],
)
def test_chunking_overlap(chunk_size: int, chunk_overlap: int) -> None:
    """Ensure chunks preserve overlap and cover the entire normalized text."""

    encoder = Encoder(chunk_size=chunk_size, chunk_overlap=chunk_overlap, fps=1)
    raw_text = "abcdefghijklmnopqrstuvwxyz"

    chunks: List[str] = encoder._chunk_text(raw_text)
    assert chunks, "Chunking should yield at least one chunk"
    assert all(len(chunk) <= chunk_size for chunk in chunks)

    # Validate overlap between consecutive chunks when more than one chunk exists.
    if len(chunks) > 1:
        for first, second in zip(chunks, chunks[1:]):
            assert first[-chunk_overlap:] == second[:chunk_overlap]

    # Reconstruct the text while respecting overlap boundaries.
    reconstructed = chunks[0]
    for chunk in chunks[1:]:
        reconstructed += chunk[chunk_overlap:]

    normalized = " ".join(raw_text.split())
    assert reconstructed == normalized

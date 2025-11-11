# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""Validate QR-code generation and decoding for encoder-produced frames."""
from __future__ import annotations

import json

import numpy as np
import pytest
from PIL import Image
from pyzbar.pyzbar import decode as decode_qr

from memvid_tool.encoder import ChunkRecord, Encoder


@pytest.mark.parametrize("payload", ["Knowledge chunk", "Another sample chunk with metadata"])
def test_qr_roundtrip(payload: str) -> None:
    """Ensure QR payloads survive encode/decode operations."""

    encoder = Encoder(chunk_size=128, chunk_overlap=0, fps=1)
    record = ChunkRecord(
        chunk_id=0,
        text=payload,
        embedding=np.zeros(3, dtype=float),
        frame_number=0,
        metadata={"source": "unit-test"},
    )

    frames = encoder._generate_frames([record])
    assert len(frames) == 1

    image = Image.fromarray(frames[0])
    decoded = decode_qr(image)
    assert decoded, "Expected QR decode to return data"

    data = json.loads(decoded[0].data.decode("utf-8"))
    assert data["text"] == payload
    assert data["metadata"]["source"] == "unit-test"

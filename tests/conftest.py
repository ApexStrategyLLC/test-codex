# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""Pytest configuration and shared fixtures for the memvid_tool test suite."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import numpy as np
import pytest

import memvid_tool.encoder as encoder_module


class _DummySentenceTransformer:
    """Lightweight stand-in for :class:`sentence_transformers.SentenceTransformer`."""

    def __init__(self, model_name: str) -> None:  # pragma: no cover - trivial
        self.model_name = model_name

    def encode(self, texts, convert_to_numpy: bool = True, show_progress_bar: bool = False):
        """Return deterministic vectors keyed on keyword presence."""

        def _vectorize(text: str) -> np.ndarray:
            tokens = text.lower().split()
            vector = np.zeros(3, dtype=float)
            if "python" in tokens:
                vector[0] = 1.0
            if "java" in tokens:
                vector[1] = 1.0
            if "golang" in tokens or "go" in tokens:
                vector[2] = 1.0
            if not vector.any():
                # Fall back to a deterministic hash based on length to avoid zeros.
                vector = np.array([
                    (len(text) % 5) / 5.0,
                    (len(text) % 7) / 7.0,
                    (len(text) % 11) / 11.0,
                ])
            return vector

        if isinstance(texts, str):
            return _vectorize(texts)
        return np.vstack([_vectorize(t) for t in texts])


@pytest.fixture(autouse=True)
def patch_sentence_transformer(monkeypatch: pytest.MonkeyPatch) -> Callable[[], _DummySentenceTransformer]:
    """Automatically patch heavy embedding models with a deterministic stub."""

    monkeypatch.setattr(encoder_module, "SentenceTransformer", _DummySentenceTransformer)

    try:
        import memvid_tool.retriever as retriever_module
    except ImportError:
        retriever_module = None
    if retriever_module is not None:
        monkeypatch.setattr(retriever_module, "SentenceTransformer", _DummySentenceTransformer)

    return _DummySentenceTransformer


class _StubClip:
    """Minimal moviepy clip used to avoid heavy video encoding during tests."""

    def __init__(self, frames, fps: int) -> None:
        self.frames = list(frames)
        self.fps = fps

    def write_videofile(self, output_path: str, **_: object) -> None:
        Path(output_path).write_bytes(b"stub-video")

    def close(self) -> None:  # pragma: no cover - trivial cleanup
        pass


@pytest.fixture(autouse=True)
def patch_moviepy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace :func:`ImageSequenceClip` with a lightweight stub."""

    monkeypatch.setattr(encoder_module, "ImageSequenceClip", lambda frames, fps: _StubClip(frames, fps))

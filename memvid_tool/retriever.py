# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""memvid_tool.retriever
========================

This module implements the :class:`Retriever`, which loads a knowledge video and
its semantic index to answer user queries. The retriever embeds incoming
questions, performs similarity search over stored chunk embeddings, locates the
corresponding video frames, decodes their QR payloads back into text, and
assembles contextual information for downstream consumers such as a chat
interface or language model.
"""
from __future__ import annotations

import json
import logging
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from moviepy.editor import VideoFileClip
from PIL import Image
from sentence_transformers import SentenceTransformer

from .indexer import Indexer, SearchResult

try:  # pragma: no cover - optional dependency for QR decoding
    from pyzbar.pyzbar import decode as decode_qr
except ImportError as exc:  # pragma: no cover - pyzbar is required at runtime
    raise ImportError("pyzbar is required for QR decoding in the retriever") from exc


LOGGER = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    """Representation of a retrieved chunk from the knowledge video."""

    chunk_id: int
    frame_number: int
    score: float
    text: str
    metadata: Dict[str, Any]
    frame_time: float


@dataclass
class ChatTurn:
    """Single turn in a conversational history."""

    role: str
    content: str


@dataclass
class ChatResponse:
    """Container for chat responses returned by :meth:`Retriever.chat`."""

    answer: str
    retrieved_chunks: List[RetrievedChunk]
    prompt: str


class Retriever:
    """Retrieve knowledge by querying the encoded video representation.

    The retriever lazily loads the semantic index persisted by
    :class:`memvid_tool.indexer.Indexer` and opens the knowledge video for random
    frame access. Incoming queries are embedded using the same model as the
    encoder, enabling cosine similarity search against stored chunk embeddings.
    For each match, the corresponding frame is extracted and decoded via QR
    codes to reconstruct the chunk text, which forms part of the returned
    context.
    """

    def __init__(
        self,
        video_path: Path | str,
        index_path: Path | str,
        *,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        default_top_k: int = 5,
        frame_cache_size: int = 8,
    ) -> None:
        """Initialize the retriever.

        Args:
            video_path: Path to the encoded knowledge video.
            index_path: Path to the persisted semantic index JSON file produced
                by :class:`Indexer`.
            embedding_model: Identifier of the sentence-transformers model used
                to embed queries. Must match the model used during encoding.
            default_top_k: Default number of neighbours returned when
                :meth:`search` is invoked without ``top_k``.
            frame_cache_size: Maximum number of decoded frames retained in an
                in-memory cache to reduce repeated I/O.
        """

        self.video_path = Path(video_path)
        self.index_path = Path(index_path)
        self.default_top_k = default_top_k
        self.frame_cache_size = max(frame_cache_size, 0)

        self._model = SentenceTransformer(embedding_model)
        self._indexer: Optional[Indexer] = None
        self._video_clip: Optional[VideoFileClip] = None
        self._frame_cache: "OrderedDict[int, np.ndarray]" = OrderedDict()

        LOGGER.debug(
            "Initialized Retriever with video=%s index=%s model=%s",
            self.video_path,
            self.index_path,
            embedding_model,
        )

    # ------------------------------------------------------------------
    # Resource management
    # ------------------------------------------------------------------
    def load_resources(self) -> None:
        """Load the semantic index and open the video clip for frame access."""

        if not self.index_path.exists():
            raise FileNotFoundError(f"Index file not found: {self.index_path}")
        if not self.video_path.exists():
            raise FileNotFoundError(f"Video file not found: {self.video_path}")

        self._indexer = Indexer(persist_path=self.index_path)
        self._indexer.load_index()

        self._video_clip = VideoFileClip(str(self.video_path))
        entry_count = len(getattr(self._indexer, "_entries", []))
        LOGGER.info(
            "Loaded retriever resources: %s entries, video fps=%s",
            entry_count,
            getattr(self._video_clip, "fps", "unknown"),
        )

    def close(self) -> None:
        """Release underlying resources."""

        if self._video_clip is not None:
            self._video_clip.close()
            self._video_clip = None
        self._frame_cache.clear()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def search(self, query: str, top_k: Optional[int] = None) -> List[RetrievedChunk]:
        """Search the index and return the best matching chunks."""

        if not query:
            raise ValueError("query must be a non-empty string")
        self._ensure_resources()

        assert self._indexer is not None
        query_embedding = self._model.encode(query, convert_to_numpy=True, show_progress_bar=False)
        results = self._indexer.query_index(query_embedding, top_k=top_k or self.default_top_k)
        retrieved: List[RetrievedChunk] = []
        for result in results:
            chunk = self._materialize_result(result)
            if chunk:
                retrieved.append(chunk)
        return retrieved

    def chat(self, query: str, history: Optional[Sequence[ChatTurn]] = None, *, top_k: Optional[int] = None) -> ChatResponse:
        """Answer a conversational query using retrieved context.

        The method embeds the user query, retrieves the most relevant chunks,
        builds a prompt that includes prior chat history and retrieved context,
        and returns a placeholder response. Integrators can override
        :meth:`_call_llm` to connect to a concrete LLM backend.
        """

        retrieved_chunks = self.search(query, top_k=top_k)
        prompt = self._compose_prompt(query, history or [], retrieved_chunks)
        answer = self._call_llm(prompt, retrieved_chunks)
        return ChatResponse(answer=answer, retrieved_chunks=retrieved_chunks, prompt=prompt)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _ensure_resources(self) -> None:
        if self._indexer is None or self._video_clip is None:
            self.load_resources()

    def _materialize_result(self, result: SearchResult) -> Optional[RetrievedChunk]:
        frame = self._get_frame(result.frame_number)
        decoded_text = self._decode_frame(frame)
        text = decoded_text if decoded_text else result.text
        metadata = dict(result.metadata)
        frame_time = self._frame_time(result.frame_number)
        return RetrievedChunk(
            chunk_id=result.chunk_id,
            frame_number=result.frame_number,
            score=result.score,
            text=text,
            metadata=metadata,
            frame_time=frame_time,
        )

    def _get_frame(self, frame_number: int) -> np.ndarray:
        """Retrieve a frame as a numpy array, using an LRU cache."""

        if frame_number < 0:
            raise ValueError("frame_number must be non-negative")
        if frame_number in self._frame_cache:
            frame = self._frame_cache.pop(frame_number)
            self._frame_cache[frame_number] = frame
            return frame

        assert self._video_clip is not None
        fps = getattr(self._video_clip, "fps", None)
        if not fps:
            raise RuntimeError("Video clip FPS is unavailable")
        timestamp = frame_number / fps
        frame = self._video_clip.get_frame(timestamp)
        self._cache_frame(frame_number, frame)
        return frame

    def _cache_frame(self, frame_number: int, frame: np.ndarray) -> None:
        if self.frame_cache_size <= 0:
            return
        self._frame_cache[frame_number] = frame
        while len(self._frame_cache) > self.frame_cache_size:
            self._frame_cache.popitem(last=False)

    def _frame_time(self, frame_number: int) -> float:
        assert self._video_clip is not None
        fps = getattr(self._video_clip, "fps", None)
        if not fps:
            return 0.0
        return frame_number / fps

    def _decode_frame(self, frame: np.ndarray) -> Optional[str]:
        """Decode a QR payload from a video frame."""

        image = Image.fromarray(frame)
        decoded = decode_qr(image)
        if not decoded:
            LOGGER.warning("Failed to decode QR code for frame")
            return None
        # Return the first decoded payload; multiple codes per frame are not expected.
        payload = decoded[0].data.decode("utf-8")
        try:
            parsed = json.loads(payload)
            return str(parsed.get("text", payload))
        except json.JSONDecodeError:
            LOGGER.debug("QR payload was not JSON; returning raw text")
            return payload

    def _compose_prompt(
        self,
        query: str,
        history: Sequence[ChatTurn],
        retrieved: Sequence[RetrievedChunk],
    ) -> str:
        parts = ["System: You are a helpful assistant that answers questions using provided context."]
        for turn in history:
            parts.append(f"{turn.role.capitalize()}: {turn.content}")
        if retrieved:
            context_blocks = [f"Chunk {chunk.chunk_id}: {chunk.text}" for chunk in retrieved]
            parts.append("Context:\n" + "\n".join(context_blocks))
        parts.append(f"User: {query}")
        parts.append("Assistant:")
        return "\n\n".join(parts)

    def _call_llm(self, prompt: str, retrieved: Sequence[RetrievedChunk]) -> str:
        """Placeholder LLM invocation returning a templated response."""

        summary = " ".join(chunk.text for chunk in retrieved[:2]) if retrieved else "(no context)"
        return f"[Stubbed response based on retrieved context]: {summary}"


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


if __name__ == "__main__":
    _configure_logging()

    demo_video = Path("demo_outputs/demo_video.mp4")
    demo_index = Path("demo_outputs/demo_index.json")
    if demo_video.exists() and demo_index.exists():
        retriever = Retriever(demo_video, demo_index)
        try:
            chunks = retriever.search("What is Python?")
            for chunk in chunks:
                print(
                    f"chunk_id={chunk.chunk_id} frame={chunk.frame_number} score={chunk.score:.3f} text={chunk.text[:60]}..."
                )
        finally:
            retriever.close()
    else:
        LOGGER.info("Demo artifacts not found. Run the encoder and indexer demos first.")

# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""memvid_tool.encoder
=======================

This module implements the :class:`Encoder`, which ingests raw text or document
files, chunks the content, generates embeddings, encodes chunks as QR images,
and assembles those frames into a knowledge video representation. The encoder is
responsible for preparing downstream index metadata that subsequent modules can
persist and query.
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
from moviepy.editor import ImageSequenceClip
from PIL import Image
import qrcode
from qrcode.constants import ERROR_CORRECT_M
from sentence_transformers import SentenceTransformer
from PyPDF2 import PdfReader


LOGGER = logging.getLogger(__name__)


@dataclass
class ChunkRecord:
    """Container for a single text chunk and associated metadata."""

    chunk_id: int
    text: str
    embedding: np.ndarray
    frame_number: int
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_serializable(self) -> Dict[str, Any]:
        """Return a JSON-serializable representation of the chunk record."""

        return {
            "chunk_id": self.chunk_id,
            "text": self.text,
            "embedding": self.embedding.tolist(),
            "frame_number": self.frame_number,
            "metadata": self.metadata,
        }


class Encoder:
    """Encode textual knowledge into a video representation.

    The encoder ingests text or documents, performs configurable chunking and
    embedding, converts each chunk into a QR-code frame, and finally assembles a
    video file containing the knowledge representation. The same encoder also
    prepares structured metadata describing the chunk-to-frame mapping so that
    retrievers can build an efficient semantic index.
    """

    def __init__(
        self,
        *,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        frame_resolution: Tuple[int, int] = (512, 512),
        fps: int = 1,
        qr_error_correction: int = ERROR_CORRECT_M,
    ) -> None:
        """Initialize the encoder.

        Args:
            chunk_size: Maximum token length (approximated by characters) for
                each chunk. Increase for larger context at the expense of
                embedding cost.
            chunk_overlap: Number of characters overlapped between consecutive
                chunks to preserve continuity.
            embedding_model: HuggingFace sentence transformer model identifier.
            frame_resolution: Pixel dimensions for generated frames.
            fps: Frames per second for the output video.
            qr_error_correction: Error correction level for QR codes.
        """

        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if not 0 <= chunk_overlap < chunk_size:
            raise ValueError("chunk_overlap must be >= 0 and less than chunk_size")
        if fps <= 0:
            raise ValueError("fps must be positive")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.frame_resolution = frame_resolution
        self.fps = fps
        self.qr_error_correction = qr_error_correction
        self._documents: List[Tuple[str, Dict[str, Any]]] = []
        self._model = SentenceTransformer(embedding_model)

        LOGGER.debug(
            "Initialized Encoder with chunk_size=%s chunk_overlap=%s model=%s",
            chunk_size,
            chunk_overlap,
            embedding_model,
        )

    # ------------------------------------------------------------------
    # Public ingestion interface
    # ------------------------------------------------------------------
    def add_text(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Register raw text for encoding.

        Args:
            text: The raw string to encode.
            metadata: Optional metadata dictionary stored alongside the text.
        """

        if not text:
            raise ValueError("text must be a non-empty string")
        stored_metadata = dict(metadata or {})
        stored_metadata.setdefault("source", "inline")
        self._documents.append((text, stored_metadata))
        LOGGER.debug("Added text input with metadata=%s", stored_metadata)

    def add_document(
        self, path: Union[str, Path], metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Read a document from disk and enqueue it for encoding.

        Supported file types include plain text (``.txt``) and PDF (``.pdf``).

        Args:
            path: Path to the document file.
            metadata: Optional metadata describing the document.
        """

        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")

        ext = file_path.suffix.lower()
        text: str
        if ext == ".txt":
            text = file_path.read_text(encoding="utf-8")
        elif ext == ".pdf":
            text = self._read_pdf(file_path)
        else:
            raise ValueError(f"Unsupported document type: {ext}")

        doc_metadata = dict(metadata or {})
        doc_metadata.setdefault("source", str(file_path))
        self.add_text(text, metadata=doc_metadata)
        LOGGER.info("Queued document %s for encoding", file_path)

    # ------------------------------------------------------------------
    # Core pipeline
    # ------------------------------------------------------------------
    def build_video(
        self,
        output_video_path: Union[str, Path],
        *,
        index_output_path: Optional[Union[str, Path]] = None,
        codec: str = "libx264",
        bitrate: Optional[str] = None,
    ) -> List[ChunkRecord]:
        """Encode queued documents into a video and optional index file.

        Args:
            output_video_path: Destination for the generated video file.
            index_output_path: Optional path to persist chunk metadata.
            codec: Video codec identifier understood by MoviePy/FFmpeg.
            bitrate: Optional bitrate string to fine-tune compression.

        Returns:
            A list of :class:`ChunkRecord` entries describing the encoded data.
        """

        if not self._documents:
            raise RuntimeError("No documents have been added to the encoder")

        chunks, chunk_metadatas = self._collect_chunks()
        LOGGER.info("Generated %s chunks across %s documents", len(chunks), len(self._documents))

        embeddings = self._embed_chunks(chunks)
        LOGGER.info("Computed embeddings with shape %s", embeddings.shape)

        chunk_records = self._create_chunk_records(chunks, chunk_metadatas, embeddings)
        frames = self._generate_frames(chunk_records)
        LOGGER.info("Generated %s frames", len(frames))

        self._assemble_video(frames, output_video_path, codec=codec, bitrate=bitrate)
        LOGGER.info("Wrote video to %s", output_video_path)

        if index_output_path is not None:
            self._write_index(chunk_records, index_output_path)
            LOGGER.info("Persisted index metadata to %s", index_output_path)

        self._documents.clear()
        LOGGER.debug("Cleared document queue after build")

        return chunk_records

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _collect_chunks(self) -> Tuple[List[str], List[Dict[str, Any]]]:
        chunks: List[str] = []
        metadatas: List[Dict[str, Any]] = []
        for text, metadata in self._documents:
            chunk_list = self._chunk_text(text)
            for local_index, chunk in enumerate(chunk_list):
                chunks.append(chunk)
                enriched_metadata = dict(metadata)
                enriched_metadata.setdefault("chunk_count", len(chunk_list))
                enriched_metadata["chunk_index"] = local_index
                metadatas.append(enriched_metadata)
        return chunks, metadatas

    def _chunk_text(self, text: str) -> List[str]:
        """Chunk raw text into overlapping segments."""

        normalized_text = " ".join(text.split())
        if len(normalized_text) <= self.chunk_size:
            return [normalized_text]

        step = self.chunk_size - self.chunk_overlap
        if step <= 0:
            raise ValueError("chunk_overlap must be less than chunk_size")

        chunks = [
            normalized_text[i : i + self.chunk_size]
            for i in range(0, len(normalized_text), step)
        ]
        return chunks

    def _embed_chunks(self, chunks: Sequence[str]) -> np.ndarray:
        """Compute embeddings for each chunk using the configured model."""

        LOGGER.debug("Embedding %s chunks", len(chunks))
        embeddings = self._model.encode(list(chunks), convert_to_numpy=True, show_progress_bar=False)
        return np.asarray(embeddings)

    def _create_chunk_records(
        self,
        chunks: Sequence[str],
        metadatas: Sequence[Dict[str, Any]],
        embeddings: np.ndarray,
    ) -> List[ChunkRecord]:
        records: List[ChunkRecord] = []
        for idx, (chunk, metadata, embedding) in enumerate(zip(chunks, metadatas, embeddings)):
            record = ChunkRecord(
                chunk_id=idx,
                text=chunk,
                embedding=embedding,
                frame_number=idx,
                metadata=dict(metadata),
            )
            records.append(record)
        return records

    def _generate_frames(self, records: Sequence[ChunkRecord]) -> List[np.ndarray]:
        """Generate QR-code frames for each chunk."""

        frames: List[np.ndarray] = []
        for record in records:
            qr = qrcode.QRCode(
                version=None,
                error_correction=self.qr_error_correction,
                box_size=10,
                border=4,
            )
            payload = json.dumps(
                {
                    "chunk_id": record.chunk_id,
                    "text": record.text,
                    "metadata": record.metadata,
                }
            )
            qr.add_data(payload)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
            img = img.resize(self.frame_resolution, Image.BILINEAR)
            frames.append(np.array(img))
        return frames

    def _assemble_video(
        self,
        frames: Sequence[np.ndarray],
        output_path: Union[str, Path],
        *,
        codec: str,
        bitrate: Optional[str] = None,
    ) -> None:
        """Assemble frames into an MP4 video using MoviePy."""

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        clip = ImageSequenceClip(list(frames), fps=self.fps)
        write_kwargs = {"codec": codec}
        if bitrate:
            write_kwargs["bitrate"] = bitrate
        clip.write_videofile(str(output_path), **write_kwargs)
        clip.close()

    def _write_index(self, records: Sequence[ChunkRecord], path: Union[str, Path]) -> None:
        """Write chunk metadata to a JSON index file."""

        index_path = Path(path)
        index_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "frame_rate": self.fps,
            "frame_resolution": self.frame_resolution,
            "chunks": [record.to_serializable() for record in records],
        }
        index_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _read_pdf(self, path: Path) -> str:
        """Extract text content from a PDF file."""

        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


if __name__ == "__main__":
    _configure_logging()
    encoder = Encoder(chunk_size=256, chunk_overlap=32, fps=1)
    encoder.add_text(
        "Python is a versatile programming language used for scripting, data science, and automation.",
        metadata={"source": "demo"},
    )
    demo_video_path = Path("demo_outputs/demo_video.mp4")
    demo_index_path = Path("demo_outputs/demo_index.json")
    os.makedirs(demo_video_path.parent, exist_ok=True)
    records = encoder.build_video(demo_video_path, index_output_path=demo_index_path)
    print(f"Generated {len(records)} chunk records. Video saved to {demo_video_path}.")

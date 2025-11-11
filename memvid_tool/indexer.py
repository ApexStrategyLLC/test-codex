# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""memvid_tool.indexer
=======================

This module implements the :class:`Indexer`, which is responsible for taking
chunk embeddings produced by :class:`memvid_tool.encoder.Encoder`, persisting the
resulting metadata, and providing a semantic search interface that maps chunk
identifiers back to their associated video frame numbers. The indexer supports
multiple backend implementations (FAISS or scikit-learn) and exposes helpers to
persist and reload the index for later retrieval operations.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, MutableMapping, Optional, Sequence, Tuple, Union

import numpy as np

try:  # pragma: no cover - optional dependency
    import faiss  # type: ignore
    _FAISS_AVAILABLE = True
except ImportError:  # pragma: no cover - optional dependency
    faiss = None  # type: ignore
    _FAISS_AVAILABLE = False

try:
    from sklearn.neighbors import NearestNeighbors
except ImportError as exc:  # pragma: no cover - scikit-learn expected to be installed
    raise ImportError("scikit-learn is required for the brute-force index backend") from exc

try:
    # Import is optional so we guard against circular imports during testing.
    from .encoder import ChunkRecord
except ImportError:  # pragma: no cover - allows using the module without encoder present
    ChunkRecord = Any  # type: ignore


LOGGER = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Container representing a single semantic search match."""

    chunk_id: int
    frame_number: int
    score: float
    metadata: Dict[str, Any]
    text: str


class Indexer:
    """Semantic search index built on top of encoder-produced embeddings.

    The indexer consumes chunk records emitted by the encoder, extracts their
    embeddings, and builds an approximate or exact nearest-neighbour structure.
    The resulting index can be persisted to disk alongside the chunk metadata
    required to map search results back to video frames.
    """

    def __init__(
        self,
        *,
        embedding_dim: Optional[int] = None,
        index_type: str = "auto",
        metric: str = "cosine",
        persist_path: Optional[Union[str, Path]] = None,
    ) -> None:
        """Initialize the indexer.

        Args:
            embedding_dim: Expected dimensionality of embeddings. If omitted, it
                is inferred during :meth:`build_index`.
            index_type: Backend type, ``"faiss"`` for FAISS (if installed),
                ``"brute"`` for scikit-learn's brute-force neighbour search, or
                ``"auto"`` to choose FAISS when available.
            metric: Distance metric (``"cosine"`` or ``"l2"``).
            persist_path: Optional default path used when saving/loading the
                index. Individual method calls can override this value.
        """

        self.embedding_dim = embedding_dim
        self.metric = metric.lower()
        if self.metric not in {"cosine", "l2"}:
            raise ValueError("metric must be 'cosine' or 'l2'")

        self.index_type = self._resolve_backend(index_type)
        self.persist_path = Path(persist_path) if persist_path else None

        self._embeddings: Optional[np.ndarray] = None
        self._entries: List[Dict[str, Any]] = []
        self._index_backend: Any = None

        LOGGER.debug(
            "Initialized Indexer with embedding_dim=%s index_type=%s metric=%s",
            embedding_dim,
            self.index_type,
            self.metric,
        )

    # ------------------------------------------------------------------
    # Index construction
    # ------------------------------------------------------------------
    def build_index(self, records: Sequence[Union[ChunkRecord, MutableMapping[str, Any]]]) -> None:
        """Build a semantic index from encoder chunk records.

        Args:
            records: A sequence of :class:`ChunkRecord` instances or dictionaries
                that provide ``chunk_id``, ``frame_number``, ``embedding``,
                ``text``, and ``metadata`` keys.
        """

        if not records:
            raise ValueError("records must contain at least one element")

        embeddings, entries = self._extract_arrays(records)
        if self.embedding_dim is None:
            self.embedding_dim = embeddings.shape[1]
        elif embeddings.shape[1] != self.embedding_dim:
            raise ValueError(
                f"Provided embeddings dimension {embeddings.shape[1]} does not match expected {self.embedding_dim}"
            )

        self._embeddings = embeddings.astype(np.float32)
        self._entries = entries
        self._index_backend = self._create_backend(self._embeddings)
        LOGGER.info("Built index with %s embeddings using %s backend", len(self._entries), self.index_type)

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------
    def save_index(self, path: Optional[Union[str, Path]] = None) -> Path:
        """Persist embeddings and metadata to disk.

        Args:
            path: Optional override for the persistence location.

        Returns:
            The resolved path where the index payload was written.
        """

        if self._embeddings is None or not self._entries:
            raise RuntimeError("Cannot save index before it has been built")

        output_path = self._resolve_path(path)
        payload = {
            "version": 1,
            "index_type": self.index_type,
            "metric": self.metric,
            "embedding_dim": self.embedding_dim,
            "entries": self._entries,
            "embeddings": self._embeddings.tolist(),
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        LOGGER.info("Saved index to %s", output_path)
        return output_path

    def load_index(self, path: Optional[Union[str, Path]] = None) -> None:
        """Load embeddings and metadata from disk and rebuild the backend."""

        input_path = self._resolve_path(path)
        if not input_path.exists():
            raise FileNotFoundError(f"Index file not found: {input_path}")

        payload = json.loads(input_path.read_text(encoding="utf-8"))
        self.index_type = payload.get("index_type", self.index_type)
        self.metric = payload.get("metric", self.metric)
        self.embedding_dim = payload.get("embedding_dim", self.embedding_dim)

        embeddings = np.asarray(payload.get("embeddings", []), dtype=np.float32)
        if embeddings.size == 0:
            raise ValueError("Index file did not contain embeddings")

        self._embeddings = embeddings
        self._entries = list(payload.get("entries", []))
        if not self._entries:
            raise ValueError("Index file did not contain metadata entries")

        self._index_backend = self._create_backend(self._embeddings)
        LOGGER.info("Loaded index from %s with %s entries", input_path, len(self._entries))

    # ------------------------------------------------------------------
    # Query interface
    # ------------------------------------------------------------------
    def query_index(self, query_vector: Union[np.ndarray, Sequence[float]], top_k: int = 5) -> List[SearchResult]:
        """Perform a semantic search against the index.

        Args:
            query_vector: Embedding of the query text using the same model as the
                encoder.
            top_k: Number of nearest neighbours to retrieve.

        Returns:
            A list of :class:`SearchResult` entries ordered by similarity.
        """

        if self._index_backend is None or self._embeddings is None:
            raise RuntimeError("Index has not been built or loaded")
        if top_k <= 0:
            raise ValueError("top_k must be positive")

        vector = np.asarray(query_vector, dtype=np.float32).reshape(1, -1)
        if vector.shape[1] != self._embeddings.shape[1]:
            raise ValueError(
                f"Query vector dimensionality {vector.shape[1]} does not match index dimension {self._embeddings.shape[1]}"
            )

        if self.index_type == "faiss":
            vector = vector.copy()
            if self.metric == "cosine":
                assert faiss is not None  # for type checkers
                faiss.normalize_L2(vector)
            distances, indices = self._index_backend.search(vector, min(top_k, len(self._entries)))
            scores = self._format_scores(distances[0])
            indices = indices[0]
        else:
            distances, indices = self._index_backend.kneighbors(vector, n_neighbors=min(top_k, len(self._entries)))
            scores = self._format_scores(distances[0])
            indices = indices[0]

        results: List[SearchResult] = []
        for idx, score in zip(indices, scores):
            if idx < 0:
                continue
            entry = self._entries[int(idx)]
            result = SearchResult(
                chunk_id=int(entry["chunk_id"]),
                frame_number=int(entry["frame_number"]),
                score=float(score),
                metadata=dict(entry.get("metadata", {})),
                text=str(entry.get("text", "")),
            )
            results.append(result)
        return results

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _resolve_backend(self, index_type: str) -> str:
        normalized = index_type.lower()
        if normalized == "auto":
            normalized = "faiss" if _FAISS_AVAILABLE else "brute"
        if normalized not in {"faiss", "brute"}:
            raise ValueError("index_type must be 'auto', 'faiss', or 'brute'")
        if normalized == "faiss" and not _FAISS_AVAILABLE:
            raise ValueError("FAISS backend requested but faiss library is not installed")
        return normalized

    def _extract_arrays(
        self, records: Sequence[Union[ChunkRecord, MutableMapping[str, Any]]]
    ) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        embeddings: List[np.ndarray] = []
        entries: List[Dict[str, Any]] = []
        for record in records:
            if hasattr(record, "embedding"):
                embedding = np.asarray(record.embedding, dtype=np.float32)
                chunk_id = getattr(record, "chunk_id")
                frame_number = getattr(record, "frame_number")
                metadata = getattr(record, "metadata")
                text = getattr(record, "text")
            else:
                mapping = record
                embedding = np.asarray(mapping["embedding"], dtype=np.float32)
                chunk_id = mapping["chunk_id"]
                frame_number = mapping["frame_number"]
                metadata = mapping.get("metadata", {})
                text = mapping.get("text", "")

            embeddings.append(embedding)
            entries.append(
                {
                    "chunk_id": int(chunk_id),
                    "frame_number": int(frame_number),
                    "metadata": dict(metadata),
                    "text": str(text),
                }
            )
        stacked = np.vstack(embeddings)
        return stacked, entries

    def _create_backend(self, embeddings: np.ndarray) -> Any:
        if self.index_type == "faiss":
            assert faiss is not None  # Satisfy type checker
            if self.metric == "cosine":
                embeddings = embeddings.copy()
                faiss.normalize_L2(embeddings)
                index = faiss.IndexFlatIP(embeddings.shape[1])
            else:  # L2 metric
                index = faiss.IndexFlatL2(embeddings.shape[1])
            index.add(embeddings)
            return index

        metric = "cosine" if self.metric == "cosine" else "euclidean"
        index = NearestNeighbors(metric=metric)
        index.fit(embeddings)
        return index

    def _format_scores(self, distances: np.ndarray) -> np.ndarray:
        if self.metric == "cosine":
            if self.index_type == "faiss":
                return distances  # Already cosine similarity after normalization
            return 1.0 - distances  # sklearn returns cosine distance
        return -distances  # Lower distance => higher score

    def _resolve_path(self, path: Optional[Union[str, Path]]) -> Path:
        resolved = Path(path) if path is not None else self.persist_path
        if resolved is None:
            raise ValueError("A path must be provided either during initialization or method call")
        return resolved


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


if __name__ == "__main__":
    _configure_logging()

    # Demonstration: construct a toy index using dummy embeddings.
    dummy_records = [
        {
            "chunk_id": 0,
            "frame_number": 0,
            "text": "Python is a programming language",
            "metadata": {"source": "demo"},
            "embedding": np.random.rand(384).tolist(),
        },
        {
            "chunk_id": 1,
            "frame_number": 1,
            "text": "NumPy provides fast numerical arrays",
            "metadata": {"source": "demo"},
            "embedding": np.random.rand(384).tolist(),
        },
    ]

    indexer = Indexer(embedding_dim=384, index_type="brute", metric="cosine", persist_path=Path("demo_outputs/demo_index.json"))
    indexer.build_index(dummy_records)
    indexer.save_index()

    query_vector = np.random.rand(384).astype(np.float32)
    results = indexer.query_index(query_vector, top_k=2)
    for result in results:
        print(f"chunk_id={result.chunk_id} frame={result.frame_number} score={result.score:.3f}")

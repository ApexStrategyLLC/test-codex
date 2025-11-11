<!-- Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online -->

# memvid_tool

`memvid_tool` is a modular Python package for converting textual knowledge bases into QR-encoded videos and retrieving information via semantic search. The project is inspired by Memvid and is structured for production use with a clean CLI and API surface, configuration management, and automated tests.

## Architecture Overview

The system is organised around three primary services and a thin CLI layer:

- **Encoder (`memvid_tool.encoder`)** – Ingests text or documents, performs configurable chunking and embedding, generates QR frames, and assembles a knowledge video while emitting chunk metadata.
- **Indexer (`memvid_tool.indexer`)** – Builds a semantic search index from encoder outputs, persists embeddings and metadata, and supports cosine/L2 queries using FAISS or scikit-learn.
- **Retriever (`memvid_tool.retriever`)** – Loads the video plus index, embeds user queries, performs similarity search, extracts frames, decodes QR payloads, and prepares context for responses or chat workflows.
- **Chat Interface (`memvid_tool.chat_interface`)** – Wraps the retriever with conversation management and optional LLM integration.
- **CLI (`memvid_tool.cli`)** – Provides `build`, `search`, and `chat` commands to orchestrate end-to-end flows.

Supporting utilities cover QR generation/decoding, video encoding helpers, metadata persistence, and configuration management. Artifacts produced during encoding include:

- MP4 knowledge video containing QR-coded frames.
- JSON metadata from the encoder describing chunk↔frame mappings.
- Search index JSON (or binary) storing embeddings, metadata, and backend configuration.

## Data Flow

1. **Input ingestion** – Text or PDF documents are added via `Encoder.add_text` / `Encoder.add_document`.
2. **Chunking** – Configurable chunk size and overlap normalise text into manageable segments while preserving context continuity.
3. **Embedding** – Each chunk is embedded using a SentenceTransformer model (configurable identifier).
4. **Frame generation** – For every chunk, QR images encode the payload (chunk text + metadata) at the requested frame resolution and error-correction level.
5. **Video assembly** – Frames are sequenced into an MP4 clip (`libx264` by default) using MoviePy/FFmpeg settings such as FPS and bitrate.
6. **Indexing** – Chunk records feed the `Indexer`, which persists embeddings and metadata and exposes semantic search.
7. **Retrieval** – Queries are embedded, compared against the index, mapped to frame numbers, frames are decoded via QR, and results returned to callers or used to build LLM prompts.

## Configuration Highlights

| Parameter | Location | Purpose |
| --- | --- | --- |
| `chunk_size`, `chunk_overlap` | `Encoder` | Balance chunk granularity against embedding cost and context continuity. |
| `frame_resolution`, `fps`, `codec`, `bitrate` | `Encoder.build_video` | Influence video size, decode reliability, and playback characteristics. |
| `qr_error_correction` | `Encoder` | Controls QR resilience vs. payload capacity. |
| `index_type`, `metric`, `embedding_dim` | `Indexer` | Select FAISS or brute-force neighbours and similarity metric. |
| `default_top_k`, `frame_cache_size` | `Retriever` | Tune retrieval breadth and cache behaviour. |
| `ChatAgentConfig` | `chat_interface` | Manage OpenAI model, temperature, and prompt limits. |

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

To install the package using its packaging metadata, run:

```bash
pip install .
# or, once published to PyPI
pip install memvid_tool
```

The requirements file lists core libraries such as `sentence_transformers`, `qrcode`, `moviepy`, `faiss-cpu`, `pyzbar`, `scikit-learn`, and `openai`.

## CLI Usage

```bash
# Build knowledge video & index from a directory of documents
python -m memvid_tool.cli build \
    --input-dir docs/ \
    --output-video outputs/knowledge.mp4 \
    --output-index outputs/knowledge_index.json \
    --chunk-size 512 \
    --overlap 64

# Semantic search against an existing video + index
python -m memvid_tool.cli search \
    --video outputs/knowledge.mp4 \
    --index outputs/retrieval_index.json \
    --query "Explain backpropagation" \
    --top-k 3

# Launch interactive chat session powered by retrieved context
python -m memvid_tool.cli chat \
    --video outputs/knowledge.mp4 \
    --index outputs/retrieval_index.json
```

## Library Usage Example

```python
from pathlib import Path

from memvid_tool.encoder import Encoder
from memvid_tool.indexer import Indexer
from memvid_tool.retriever import Retriever

encoder = Encoder(chunk_size=512, chunk_overlap=32)
encoder.add_text("Some text about neural networks", metadata={"source": "notes.txt"})
records = encoder.build_video(Path("mykb.mp4"), index_output_path=Path("encoder_index.json"))

indexer = Indexer(index_type="auto", persist_path=Path("retrieval_index.json"))
indexer.build_index(records)
indexer.save_index()

retriever = Retriever(Path("mykb.mp4"), Path("retrieval_index.json"))
results = retriever.search("What are neural networks?", top_k=3)
for chunk in results:
    print(chunk.text)
retriever.close()
```

## Running Tests

```bash
pytest
```

The test-suite stubs heavyweight dependencies to keep runtime small while covering chunking behaviour, QR round-trips, video build metadata, and a retrieval smoke test.

## Examples

Run the bundled workflow example:

```bash
python examples/example_build_and_query.py
```

Outputs are written to the `example_outputs/` directory.

## Limitations & Future Work

- Video fidelity impacts QR decode accuracy; adjust bitrate and resolution to balance storage vs. reliability.
- Large knowledge bases may require sharded videos or hierarchical indices to manage retrieval latency.
- Incremental updates and federation across multiple videos are not yet supported.
- LLM integration ships with a stubbed response; configure API keys and models in `ChatAgentConfig` for production use.
- GPU-accelerated encoding/decoding and multimodal support (images/audio) remain future enhancements.

## Repository Layout

```
memvid_tool/
├── encoder.py
├── indexer.py
├── retriever.py
├── chat_interface.py
├── cli.py
├── README.md  # this file
├── tests/
│   ├── test_chunking.py
│   ├── test_qr_roundtrip.py
│   ├── test_video_build.py
│   └── test_retrieval_accuracy.py
└── examples/
    └── example_build_and_query.py
```

The `memvid_master_prompt.md` file captures the full architecture and code-generation brief for future reference.

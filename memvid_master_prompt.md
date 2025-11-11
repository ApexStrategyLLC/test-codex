<!-- Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online -->

# Memvid Tool Architecture and Prompt Specification

## Stage 1: Architecture Summary
1. **High-level architecture**
   - **Ingestion Module**: Accepts raw text input and optional uploaded files (PDF, Markdown, plain text). Normalizes and extracts text using format-specific parsers (e.g., `pdfminer.six`, Markdown parser). Passes normalized text to the chunker.
   - **Chunker**: Splits text into overlapping chunks based on token or character counts. Responsible for configurable chunk size and overlap. Outputs ordered list of chunks with metadata (source, position).
   - **Embedding Module**: Uses `sentence_transformers` model (default: `all-mpnet-base-v2`) to transform chunks into embeddings. Handles batching, GPU/CPU selection, and caching. Outputs embeddings with chunk metadata.
   - **Frame Generator**: Converts chunk text to QR images (via `qrcode` with high error correction) optionally overlaying metadata titles. Manages frame resolution scaling and optionally stores PNGs before video encoding.
   - **Video Encoder**: Uses `ffmpeg-python` or `moviepy` to assemble frames into MP4 (default codec H.264). Configurable fps, codec, CRF. Produces final video file representing knowledge base.
   - **Indexer**: Persists embeddings, chunk metadata, frame mappings to index file (JSON or binary). Supports FAISS index for fast similarity search. Stores config snapshot.
   - **Retriever**: Loads index and video, embeds queries, performs similarity search, retrieves corresponding frames, decodes QR to chunk text, and prepares context. Supports caching of decoded chunks/frames.
   - **Chat Interface**: Wraps retriever, maintains conversation history, crafts prompts for LLM (e.g., OpenAI API) and returns answers with citations.
   - **CLI/API Layer**: Exposes build/search/chat commands and library classes.
   - **Dependencies**: `sentence_transformers`, `faiss-cpu` or `scikit-learn`, `qrcode`, `Pillow`, `opencv-python` or `ffmpeg-python`, `numpy`, `pdfminer.six`, optional OpenAI client.
   - **File formats**: MP4 video (H.264), index file in JSON (with optional separate FAISS binary), cached PNG frames (optional), metadata JSON entries.
   - **Search pipeline**: Query → embedding → similarity search → top-k chunks → frame mapping → frame extraction → QR decoding → context assembly.
   - **Retrieval pipeline**: Similar to search but extends to LLM prompt creation with context, optionally re-ranking by metadata.
   - **Trade-offs**:
     - Larger chunk size reduces overhead but lowers granularity; smaller chunks improve recall but increase video length and index size.
     - Codec choice: H.264 offers compatibility but moderate compression; H.265 better compression but less support; lossless codecs yield larger files but preserve QR fidelity.
     - High fps results in shorter videos for same chunk count but increases encoding complexity.
     - Higher resolution improves QR readability but increases storage; error correction levels influence robustness vs capacity.
     - Embedding model choice impacts accuracy, speed, resource requirements.

2. **Component interaction overview**
   - Ingest → Chunking → Embedding → QR/Frame Generation → Video Encoding → Indexing
   - Query → Embedding → Semantic Search → Frame Retrieval → QR Decoding → Context Assembly → LLM Prompt → Response

3. **Key configuration parameters & impacts**
   - `chunk_size`, `overlap`: Affect number of chunks, video length, retrieval granularity.
   - `frame_resolution`: Determines QR capacity, video file size, decoding reliability.
   - `fps`: Controls video duration; higher fps may reduce playback length but may challenge decoding tools.
   - `codec`, `crf`/bitrate: Influence compatibility vs compression; lower CRF = higher quality, larger files.
   - `embedding_model`, `batch_size`: Affect accuracy, build time, memory.
   - `cache_dir`, `frame_cache_size`: Balance speed vs disk usage when retrieving frames.
   - `index_backend` (FAISS vs sklearn): Determines retrieval speed vs dependencies.
   - `error_correction_level`: High levels improve robustness but reduce QR data capacity.
   - `top_k`: Controls number of chunks returned; higher improves recall but increases LLM context size/cost.

## Stage 2: Data-Flow & Pipeline
1. **Step-by-step pipeline**
   1. **Input ingestion**: Accept raw text or document files; extract text via format-specific loaders. Input: file paths or strings. Output: normalized text segments with metadata (source filename, page).
   2. **Chunking**: Split text into overlapping chunks (e.g., 512 tokens with 50 overlap). Input: text segments. Output: list of chunks with IDs, ordering, metadata.
   3. **Embedding**: Encode chunks using sentence transformer. Inputs: chunk texts. Outputs: embeddings (numpy arrays) with chunk IDs. Parameters: `embedding_model`, `batch_size`, `device`.
   4. **Frame/QR mapping**: For each chunk, generate QR image representing chunk text and metadata. Inputs: chunk text/metadata. Outputs: PNG images, metadata mapping chunk_id → frame_index. Config: `frame_resolution`, `qr_error_correction`, overlay options.
   5. **Video construction**: Combine images into video using `ffmpeg-python` or `moviepy`. Inputs: ordered images. Outputs: MP4 file. Config: `fps`, `codec`, `crf`, `bitrate`.
   6. **Index creation**: Persist embeddings and metadata to index file (JSON + binary). Input: embeddings, mapping. Output: index files (e.g., `knowledge_index.json`, optional `knowledge_index.faiss`). Parameters: `index_backend`, `metric`, `top_k_default`.
   7. **Query handling**: Accept user query, embed via same model. Input: query string. Output: query embedding.
   8. **Similarity search**: Use index to find top-k chunk IDs. Inputs: query embedding. Outputs: ranked chunk IDs and scores. Config: `top_k`, `metric`.
   9. **Frame retrieval**: Map chunk IDs to frame numbers; extract frames from video (via `opencv`/`ffmpeg`). Inputs: video path, frame numbers. Outputs: frame images. Config: caching strategy.
   10. **QR decoding**: Decode QR images to retrieve chunk text. Inputs: frame images. Outputs: chunk text and metadata.
   11. **Context assembly**: Combine chunk texts into context window. Inputs: top chunk texts. Outputs: context string, citations.
   12. **LLM prompt & response**: Formulate prompt with context and query, send to LLM, return answer.

2. **Stage details**
   - Documented in tabular form in the final prompt with inputs, outputs, algorithms, parameters (examples provided above).

3. **Optimization points**
   - Parallelize embedding and QR generation to reduce build time.
   - Cache frequently accessed frames or decoded chunk texts to avoid repeated video seeks.
   - Use FAISS GPU indices when available for large datasets.
   - Balance video compression vs QR readability; allow adjustable CRF and error correction.
   - Pre-render frames to disk for incremental updates; use streaming writes to avoid high memory usage.
   - Consider chunk deduplication and metadata filtering to reduce index size.

## Stage 3: Module Breakdown & Folder Structure
```
memvid_tool/
├── __init__.py
├── config.py             # Configuration dataclasses and defaults
├── encoder.py            # Ingestion, chunking, embedding, frame generation, video build
├── indexer.py            # Index persistence, metadata handling, FAISS integration
├── retriever.py          # Query embedding, semantic search, frame retrieval, QR decode
├── chat_interface.py     # Conversational wrapper integrating retriever and LLM
├── cli.py                # CLI entrypoints: build/search/chat
├── utils/
│   ├── __init__.py
│   ├── chunking.py       # Chunking helpers, tokenization
│   ├── embedding_utils.py# Model loading, caching, embedding wrappers
│   ├── qr_utils.py       # QR generation/decoding, PIL helpers
│   ├── video_utils.py    # Frame writing/extraction, ffmpeg wrappers
│   ├── io_utils.py       # File ingestion, PDF/text parsing
│   └── metadata_utils.py # Metadata schemas, serialization helpers
├── tests/
│   ├── __init__.py
│   ├── test_chunking.py
│   ├── test_embedding.py
│   ├── test_qr_roundtrip.py
│   ├── test_video_build.py
│   └── test_retrieval.py
├── examples/
│   └── build_and_search.py
├── README.md
├── requirements.txt
└── setup.py (or pyproject.toml)
```
- **Encoder class**: methods `add_text`, `add_file`, `build(video_path, index_path)`.
- **Indexer class**: methods `build_index(embeddings, metadata)`, `save`, `load`, `search`.
- **Retriever class**: methods `search(query, top_k)`, `_extract_frames`, `_decode_qr`.
- **ChatAgent class**: method `chat(query, history)`.
- **CLI**: commands `build`, `search`, `chat` mapping to classes.

## Stage 4: Code Generation Instructions
- Implement using Python 3.10+, follow best practices with type hints, docstrings, logging, error handling.
- Libraries: `sentence_transformers`, `faiss-cpu` (fallback to sklearn if unavailable), `qrcode`, `Pillow`, `opencv-python` or `ffmpeg-python`, `numpy`, `pdfminer.six`, `tqdm`, optional `openai`.
- Generate QR per chunk, overlay metadata (title, frame number) on image before encoding.
- Use MoviePy or ffmpeg to encode frames into MP4 with configurable codec/CRF.
- Persist index mapping chunk_id to frame number, source metadata, snippet, embedding vector.
- Retrieval pipeline loads index, video; reuses embedding model; extracts frames via frame number; decodes QR; returns structured results.
- CLI examples provided; ensure argparse-based interface.

## Stage 5: Configuration & Optimization
- Provide configuration dataclasses for chunking, embedding, video, caching.
- Support adjustable chunk size/overlap, frame resolution, fps, codec/CRF.
- Implement frame cache (LRU) to store decoded frames or chunk texts.
- Expose QR error correction level configuration.
- Index stores metadata: source, chunk_id, frame_number, text snippet, embedding vector reference.
- Outline approach for incremental updates (append new chunks and re-encode video segments, optional future work).
- Discuss trade-offs in comments/docstrings (resolution vs compression, fps vs duration, etc.).

## Stage 6: Retrieval & Chat Interface
- Implement retrieval pipeline as described; methods `search` and `chat` returning structured results with sources.
- Chat interface maintains history, supports optional conversation memory injection.
- Provide ability to inspect retrieved chunk texts and frame numbers.

## Stage 7: Deliverables & Usage
- Generate full Python package with modules above.
- Include packaging file (`setup.py` or `pyproject.toml`), `requirements.txt`.
- README describing architecture, configuration, usage examples, limitations, future work.
- Unit tests in `tests/` for chunking, embedding, QR, video build, retrieval.
- Example script in `examples/` demonstrating build/search.
- Include docstrings/comments explaining key logic.

## Stage 8: Testing & Validation
- Implement tests covering chunking overlap, embedding vector size, QR roundtrip, video build frame count, retrieval accuracy on toy dataset, performance sample, edge cases (empty input, corrupted frame, query miss).

## Stage 9: Documentation & Comments
- Ensure comprehensive docstrings/comments for complex logic (chunk↔frame mapping, index structure, QR error correction).
- README must include design decisions, limitations (codec reliability, QR decoding issues), future extensions (incremental updates, multimodal, GUI, federated videos).

## Stage 10: Master Prompt Format
Provide Codex with a single prompt instructing it to:
1. Summarize architecture (Stage 1) and data flow (Stage 2).
2. Outline module structure (Stage 3).
3. Implement full package (Stage 4 onwards) adhering to configuration and optimization guidance.
4. Generate documentation, tests, examples, and highlight future work (Stages 7–9).
5. Ensure comprehensive docstrings, comments, and README coverage.
6. Include instructions for running tests and CLI usage examples.
7. Confirm compatibility with Python 3.10+, note dependencies in `requirements.txt`.

This document serves as the canonical specification for the Codex-generated implementation.

## Stage 11: Prompt Delivery & Generation Workflow
To prepare Codex (or an equivalent generative model) to implement this specification:
1. **Session preparation**
   - Launch a coding-capable session (e.g., OpenAI Playground with the `gpt-4.1` or `gpt-5-codex` model) configured for *complete file* outputs.
   - Set temperature to a deterministic value (≈0.1) to favor consistent, reproducible code.
   - Increase `max_tokens` to allow full-module emission (at least 8k tokens, preferably higher).
2. **Prompt seeding**
   - Paste the entire contents of this document into the system or initial user message so the model treats it as ground truth requirements.
   - If the interface truncates long prompts, upload it as a file reference or chunk it sequentially while reiterating that all chunks compose a single specification.
3. **Module-by-module generation**
   - Ask Codex to focus on one module at a time (e.g., “Generate `memvid_tool/encoder.py` following Stage 4 requirements”).
   - After each module, review and run tests before proceeding; provide targeted follow-up prompts for corrections or enhancements.
4. **Iteration strategy**
   - Maintain a change log so refinements are captured for later documentation.
   - Re-embed relevant excerpts of this specification when switching modules to counter context drift.
   - Use deterministic re-prompts for flaky outputs (e.g., rerun with same prompt/settings) and diff results.
5. **Validation loop**
   - Execute the unit tests defined in Stage 8 after each major milestone.
   - Perform manual inspection of generated code for adherence to type hints, docstrings, and logging requirements.
6. **Packaging & release**
   - Once all modules and documentation are generated, confirm packaging files build successfully (e.g., `pip install -e .`).
   - Tag the repository release and archive the prompt plus session transcripts for reproducibility.

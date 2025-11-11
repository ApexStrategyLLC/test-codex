<!-- Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online -->

# Deployment & Debugging Checklist for memvid_tool

## Local Integration Testing
1. **Create a small knowledge video**
   - Prepare a handful of short text documents (≤5 KB each) covering diverse topics.
   - Run `python -m memvid_tool.cli build --input-dir <docs_dir> --output-video local_kb.mp4 --output-index local_kb_index.json --chunk-size 256 --overlap 32 --fps 1`.
   - Confirm the command finishes without errors and inspect generated artifacts.
2. **Validate index and metadata**
   - Open the encoder-generated index (`encoder_index.json`) to confirm chunk ↔ frame mapping and metadata presence.
   - Ensure frame resolution, FPS, and codec metadata align with expected deployment configuration.
3. **Run semantic search**
   - Execute `python -m memvid_tool.cli search --video local_kb.mp4 --index local_kb_index.json --query "<sample question>" --top-k 3`.
   - Verify returned chunks reference the correct sources and text snippets.
4. **Interactive chat sanity check**
   - Start `python -m memvid_tool.cli chat --video local_kb.mp4 --index local_kb_index.json` and issue 2–3 queries.
   - Confirm responses include relevant chunk summaries and that chat history is preserved between turns.
5. **Retrieval accuracy spot check**
   - Use known factoid queries where you can manually verify expected source chunks.
   - Compare semantic retrieval results against manual keyword search to confirm embeddings behave as expected.
6. **Performance sampling**
   - Record build time, index size, and retrieval latency with `time` command or built-in logging.
   - Monitor memory usage during encoding and retrieval (e.g., `ps`, `top`, or Python profiling tools).

## Server Deployment Procedure
1. **Environment preparation**
   - Provision host (VM, container, or bare metal) with Python 3.10+ and system packages: FFmpeg, libzbar (for QR decoding), optional CUDA drivers if GPU acceleration required.
   - Set up virtual environment and install package via `pip install .` or from published wheel.
2. **Dependency management**
   - Ensure multimedia libraries (`moviepy`, `ffmpeg-python`, `Pillow`) are linked against system codecs.
   - For FAISS with GPU, install `faiss-gpu`; otherwise default to `faiss-cpu` or scikit-learn backend.
3. **Hardware considerations**
   - CPU-only deployments should budget for higher build time; leverage multi-core encoding if possible.
   - GPU deployments: confirm CUDA version compatibility with FAISS and video encoding stack.
   - Allocate sufficient disk I/O throughput for reading/writing large video files (SSD recommended).
4. **Video encoding performance**
   - Preconfigure FFmpeg cache/temp directories on fast storage.
   - Tune encoder parameters (`fps`, `codec`, `bitrate`, `crf`) based on network/storage budgets.
5. **I/O and storage planning**
   - Estimate final video size: `(number_of_chunks / fps) * average_frame_size` and ensure capacity for indexes/logs.
   - Configure backup location for generated MP4 and index artifacts.
6. **Deployment steps**
   - Copy curated documents or ingest pipeline outputs into deployment environment.
   - Run build pipeline with production configuration, capturing logs to persistent storage.
   - Upload resulting MP4 and index to serving location (object storage, CDN, or application server directory).
   - Schedule periodic rebuild or incremental update jobs as needed.

## Common Debugging Tasks
- **QR decode failures**: Check video bitrate/resolution; increase QR error correction level; test decoding on raw frames before video compression.
- **Frame extraction latency**: Evaluate frame cache size in `Retriever`; pre-extract hot frames; ensure video resides on fast storage.
- **Index size vs. query speed**: Switch between FAISS and brute-force backends; adjust number of clusters or use HNSW; shard large indexes.
- **Embedding model mismatch**: Ensure encoder and retriever share identical embedding model IDs and preprocessing logic.
- **Codec compatibility**: Verify deployed players support chosen codec (e.g., H.264 baseline for broad compatibility).
- **LLM integration errors**: Confirm API keys, rate limits, and prompt size; log outgoing prompts for auditing.

## Monitoring & Logging
- Capture encoder metrics: number of documents, chunks, build duration, average chunk length.
- Record index metadata: vector dimensionality, backend type, total size on disk, rebuild timestamps.
- Track retrieval metrics: query latency (p95/p99), cache hit ratio, QR decode success rate.
- Log chat session stats: active sessions, average turn count, LLM token usage, response latency.
- Integrate with observability stack (e.g., Prometheus, ELK) for alerting on failures or performance regressions.

## Versioning & Update Strategy
- **Incremental updates**: Support append-only updates by rebuilding new chunks and merging indexes; document limitations where full rebuild is required.
- **Full rebuild**: When source documents change substantially or embedding model updates, rebuild video and index from scratch.
- **Version tagging**: Tag releases with semantic version matching artifact versions; embed version metadata inside index files.
- **Backups**: Maintain historical MP4/index artifacts for rollback; use checksums to validate integrity.
- **Deployment rollout**: Use blue/green or canary approach to switch between video/index versions with minimal downtime.

## Future Improvements
- Automate incremental video stitching with deduplication of unchanged chunks.
- Introduce distributed encoding/retrieval pipelines for large-scale deployments.
- Add real-time monitoring dashboards for chunk ingest and retrieval performance.
- Support multimodal embeddings (text + images/audio) and enriched metadata for cross-modal search.
- Explore adaptive chunk sizing based on semantic boundaries or document structure.
- Provide Terraform/Ansible playbooks for standardized infrastructure provisioning.

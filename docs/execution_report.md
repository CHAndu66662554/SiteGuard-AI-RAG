# Execution report

## Completed

- Verified Python 3.12, Node.js, npm and Git. Docker is not installed in the execution environment.
- Downloaded and inspected the specified Kaggle dataset.
- Created and executed the private GPU smoke-test notebook.
- Verified CUDA, Tesla T4, 14.56 GiB memory and dataset access on Kaggle.
- Created local data, extraction, retrieval, analytics, API, frontend, Docker and test artifacts.
- Generated observed analytics tables and three charts.
- Generated an editable 15-slide presentation with pending metrics clearly marked.
- Executed 3 automated Python tests, Python compilation checks and a React production build successfully.

## Actual dataset facts

The source contains 4,847 rows and 29 columns. All 4,847 narratives are non-empty. There are 4,844 unique `summary_nr` values. `Degree of Injury` has 2,964 `Fatal` and 1,883 `Nonfatal` values in this source export. These are observed coded values, not causal risk probabilities.

## Pending

Human labels, panel records, retrieval judgments, production Qwen2.5-3B inference, Docker execution and final evaluation metrics are pending. No pending result is represented as a completed result.

## Measured runs

- Local baseline benchmark: 100 records, 0.01 seconds, 9,955.99 records/second on this environment.
- Kaggle data preparation: complete; 4,847 rows and 29 columns exported.
- Kaggle retrieval/analytics: complete; real retrieval examples exported; evaluation pending 20 judgments.
- Kaggle open-weight extraction notebook: complete with deterministic development fallback; 4,844 unique-ID checkpointed predictions and CUDA true.
- Kaggle baseline/evaluation notebook: complete; 4,847 predictions; human evaluation pending.
- Original private GPU smoke test: complete on Tesla T4 with CUDA true and 14.56 GiB.
- Local automated tests: 3 passed.
- Frontend build: passed with Vite.
- Docker: not executable because Docker is not installed locally.

## Phase 2 verification

- Genuine Qwen2.5-3B-Instruct smoke notebook: pushed privately with GPU and internet enabled; status remained `QUEUED` during this session. No model weights or LLM-generated predictions are being claimed.
- Deterministic predictions remain labeled as baseline/fallback and are separate from the Qwen artifact path.
- Duplicate investigation: two ID groups (`220873897`, `220957740`) span five rows. All five narratives are distinct fragments; the pipeline preserves them with `record_key` and `source_row`.
- Expanded tests: 10 passed.
- Live backend: health, analytics and assessment endpoints verified on `127.0.0.1:8000`.
- Live frontend: Vite page returned HTTP 200 and its `/api/v1/health` proxy returned the backend health response.
- Docker checks: `docker`, `docker compose` and `docker info` are unavailable because Docker is not installed.
- Unified master version 5: genuine Qwen smoke passed with 10/10 JSON-valid and evidence-valid predictions, 0 failures, 3,085,938,688 parameters, Tesla T4, 3.485 GiB peak memory and 0.2027 records/second.
- Unified master version 6: genuine 100-record benchmark passed with 100 predictions, 0 failures, 3.503 GiB peak memory and 0.2328 records/second. Sentence-Transformer embeddings exported; FAISS is now installed automatically by the master pipeline.
- Unified master version 7: Kaggle reported `COMPLETE`; the UI continued displaying `RUNNING` with 0 B, but CLI recovery succeeded.
- Full-run recovery: 4,823 genuine Qwen predictions, 24 explicit per-record failures, 4,847 attempted rows, 3.611 GiB peak memory, 0.2124 records/second. Raw failed outputs are preserved for targeted retry; full inference was not repeated.
- Recovered archive validation: 21 manifest files, zero checksum mismatches, zero missing files, ZIP contains genuine LLM predictions and FAISS index.
- Phase 4 API integration: `/api/v1/health` exposes 4,823 genuine predictions; `/api/v1/artifacts/status` exposes 4,823 predictions and 24 failures; accident details include genuine LLM output.
- Failure repair: 23 malformed outputs were deterministically repaired with `json-repair`; one no-JSON output remains unresolved. Repaired outputs are separately labeled and are not new model generations.
- Frontend Phase 4 build: passed with Dashboard, Explorer, Assessment, Annotation, Independent Annotation, Retrieval, Evaluation and Methodology views.
- Evaluation scripts return explicit `pending` states until human labels and 20 retrieval judgments exist.
- Functional verification table: `docs/functional_verification.md`.
- Browser screenshots were not generated because the computer-use/browser launcher failed before initialization; no screenshot is represented as verified.
- Premium UI redesign: shared dark-sidebar layout, responsive navigation, dynamic dashboard, safety analytics bars, assessment, explorer, annotation, retrieval evaluation, model evaluation and methodology views implemented.
- Browser automation limitation: both the Windows computer-use bridge and direct node browser launcher failed before initialization with a process-security-environment error. Direct live HTTP/API verification and production build verification passed.
- Retrieval root cause: the reported stale IDs were not reproduced in the current backend; the current UI had no pooled-method judgment controls, while lightweight RRF ranked generic lexical matches too generously. Added query-dependent BM25/dense/hybrid pooled results, explicit zero-construction-term abstention, and direct relevance controls. Query 19 now returns a maintenance-focused pool and different queries produce different IDs.

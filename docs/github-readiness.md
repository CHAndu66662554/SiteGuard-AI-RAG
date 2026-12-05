# SiteGuard AI GitHub readiness

**Source release ready.** The reviewed source and presentation can be published on GitHub. The complete case-study submission still requires human evaluation and an approved delivery channel for narrative-bearing artifacts.

## 1. Repository structure

| Path | Contents |
| --- | --- |
| `backend/`, `frontend/` | FastAPI API, React UI and production build configuration |
| `ml/`, `notebooks/` | Data pipeline, extraction, retrieval and Kaggle research code |
| `scripts/` | Startup, data prep, packing, restoration and evaluation |
| `data/` | Public benchmark prompts and artifact checksum manifest |
| `docs/`, `tests/` | Methodology, application screenshots, readiness report and backend tests |
| `submission/` | Reviewed 15-slide PPTX and matching PDF |

## 2. Repository size and 3. largest files

The Git release contains **84 files, about 1.04 MB** before Git compression. The [previous isolated verification](#7-isolated-checkout-and-final-tests) measured the local workspace separately because it contains dependencies and artifacts outside Git.

| Largest release files | Bytes |
| --- | ---: |
| `submission/SiteGuard_AI_Final.pdf` | 411,856 |
| `submission/SiteGuard_AI_Final.pptx` | 260,820 |
| `docs/screenshots/methodology-desktop.png` | 99,419 |
| `docs/screenshots/evaluation-desktop.png` | 80,420 |
| `frontend/package-lock.json` | 24,652 |
| `notebooks/master/siteguard_master.py` | 17,840 |

| Large files outside Git | Bytes |
| --- | ---: |
| Original recovered full-run ZIP | 15,787,451 |
| New verified reviewer ZIP | 15,775,902 |
| `embeddings.npy` | 7,445,120 |
| `accidents.faiss` | 7,445,037 |
| `llm_predictions.jsonl` | 4,019,843 |

The working directory's largest file is the excluded PyTorch `torch_cpu.dll` at 309,509,120 bytes.

## 4. Excluded files

- Virtual environments, npm dependencies, caches, built frontend, logs and scratch files are reproducible or machine-specific.
- Authentication files, private keys, account-specific Kaggle kernel metadata and environment files stay local.
- The original CSV, narrative copies, local reviewer inputs, prediction files, saved indexes and ZIPs stay outside Git. The project-authored retrieval prompts and checksum manifest are included.
- Only the approved final PPTX and PDF are included from `submission/`. Draft decks, rehearsal material and delivery outputs remain local.
- One duplicate full-run ZIP was removed after its SHA-256 matched the retained original. Six temporary browser runs were removed after the selected screenshots were saved.

## 5. Credential and sensitive-information scan

The final scan checked the Git index content, including notes, chart workbook text, PDF text and metadata. No credential patterns or hardcoded local Windows paths matched. The slide screenshot was reviewed and contains redacted excerpts. The deck includes the candidate's approved name, source record IDs and aggregate results. The PDF and PowerPoint contain no attached reviewer archive. Raw source narratives and their derivatives remain outside Git.

Kaggle's downloaded metadata lists the dataset license as `unknown`. Qwen2.5-3B-Instruct is covered by the Qwen Research License with noncommercial scope and redistribution conditions. The all-MiniLM-L6-v2 model card lists Apache 2.0. The repository and reviewer ZIP contain no model weights. [Kaggle dataset](https://www.kaggle.com/datasets/ruqaiyaship/osha-accident-and-injury-data-1517) · [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE) · [all-MiniLM-L6-v2 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)

## 6. Artifact restoration

Download the original CSV directly from Kaggle. Request the saved reviewer ZIP through an authorized channel. The locally prepared archive is `artifacts/reviewer/siteguard-inference-verified.zip`. Its SHA-256 is `61277ce9a2849f8727f34301285f64dabdf300d1d66e1b05500e2bd15da7e0d0`.

The restore command checks all 23 archive members and the CSV. The fresh Kaggle download matched the local CSV byte-for-byte. The bundle contains the direct and repaired Qwen outputs, unresolved failures, baseline outputs, saved indexes and run metadata. Restoration requires no inference, training or model download. Existing local human review files remain in place.

## 7. Isolated checkout and final tests

- Copied the Git candidate files to an isolated directory and installed Python dependencies into a fresh virtual environment and JavaScript dependencies with `npm ci`.
- Restored the 23-member bundle and original Kaggle download. Verified 4,847 source records, 4,823 direct predictions, 23 repaired predictions and one unresolved record.
- Backend pytest passed all 12 tests, with one dependency deprecation warning. The Vite production build passed.
- The final release checks reran the 12 backend tests, the production build and the documented one-command startup. The final presentation links point to versioned files. Both presentation exports contain 15 slides or pages.
- The one-command server returned HTTP 200 for the React page, both compiled assets, API docs and health endpoint. All 20 retrieval pools returned candidates. Ten additional safety assessments each returned three distinct accidents with exact source quotes. An unrelated scenario returned no evidence.
- Docker was unavailable. The separate Kaggle GPU smoke test is outside the local pytest suite and was not rerun.

## 8. Application startup

From the repository root, using an activated Python 3.12 environment and Node.js 22.13 or newer:

```powershell
python -m pip install -r requirements.txt
npm --prefix frontend ci
python scripts/restore_artifacts.py restore "<reviewer-archive.zip>" --dataset "<original-osha.csv>"
python scripts/start.py
```

Open `http://127.0.0.1:8000`. `python scripts/start.py --skip-build` can reuse an existing production build.

## 9. GitHub push commands

For an equivalent initial release, use these commands before the first commit and remote setup. Review staged files before committing. The target is [SiteGuard-AI-RAG](https://github.com/CHAndu66662554/SiteGuard-AI-RAG).

```powershell
git add -A
git diff --cached --stat
git commit -m "Release SiteGuard AI RAG case study"
git branch -M main
git remote add origin https://github.com/CHAndu66662554/SiteGuard-AI-RAG.git
git push -u origin main
```

## 10. Remaining assignment requirements and 11. status

- Obtain the panel's 150 records, connect the approved set to the annotation queue, complete blind primary labels, and obtain an independent human assessment on 50 overlapping records.
- Complete and validate human relevance judgments across all 20 retrieval queries. Development templates and legacy saves do not establish completed human evaluation.
- Publish final field-level baseline and Qwen comparisons, human agreement, and retrieval metrics after validating the evaluation scripts against genuine judgments. The attached evaluation brief also calls for provisional AI references, a second assessment, error analysis, coded-field consistency, AI retrieval judgments and evaluation charts. The audited repository did not contain those completed outputs.
- Confirm permission for reviewer delivery. Keep the raw data and narrative-bearing outputs outside public Git unless their permissions are resolved.

AI-generated evaluation results are provisional and do not replace mandatory human evaluation. **Source and presentation release is ready. The complete assignment submission remains pending.**

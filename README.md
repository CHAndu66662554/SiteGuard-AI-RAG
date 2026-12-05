# SiteGuard AI

SiteGuard turns historical construction accident reports into structured incident fields and retrieves source narratives for pre-task safety discussions. It implements Case 5 of the Rodic AI/ML case study.

The [case study presentation (PDF)](submission/SiteGuard_AI_Final.pdf) and [editable PowerPoint](submission/SiteGuard_AI_Final.pptx) cover the architecture, verified extraction results, and a redacted application demonstration. See the [release verification report](docs/github-readiness.md) for scope and test results.

## Start locally

Use Python 3.12, Node.js 22.13+ and npm. Run the following from the repository root in an activated virtual environment. In Windows PowerShell, use `npm.cmd` if script execution blocks `npm`.

```sh
python -m pip install -r requirements.txt
npm --prefix frontend ci
python scripts/restore_artifacts.py restore "/path/to/siteguard-inference-verified.zip" --dataset "/path/to/OSHA HSE DATA_ALL ABSTRACTS 15-17_FINAL.csv"
python scripts/start.py
```

Open [the app](http://127.0.0.1:8000/) or [the API docs](http://127.0.0.1:8000/docs). The start command builds the frontend and serves both components from one process. If a development API already uses port 8000, stop it or run `python scripts/start.py --port 8013` and open port 8013 instead.

For separate development servers, run `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000` and `npm --prefix frontend run dev` from the repository root in separate terminals. Vite proxies API calls to port 8000.

### Artifact restoration

1. Download the original CSV from the [Kaggle dataset](https://www.kaggle.com/datasets/ruqaiyaship/osha-accident-and-injury-data-1517). The exact CSV is 4,847 rows and 29 columns. Its SHA-256 is `e09a2b4106e024a6dd909eba76f03fa444005e753792ce3bc659d53d617d7a23`.
2. Obtain `siteguard-inference-verified.zip` from the maintainer through an authorized reviewer channel. The archive contains the already-completed inference outputs, baseline outputs, saved indexes and run metadata. The maintainer can recreate it from the recovered files with `python scripts/restore_artifacts.py pack /path/to/siteguard-inference-verified.zip`.
3. Run the restore command above. It verifies the CSV and all 23 archive members against [the manifest](data/artifact-manifest.json), restores the saved outputs, and creates local analytics and annotation templates. Existing annotation and judgment files are preserved. The six-hour inference and model download are unnecessary.

Kaggle reports the redistribution license for this specific export as **unknown**. The raw dataset and narrative-bearing artifacts are kept outside Git. OSHA provides the underlying [Accident Investigation Search](https://www.osha.gov/help/accident-investigation). The [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE) permits noncommercial research and evaluation subject to its terms, with license and notice obligations for redistribution of model materials. This project ships neither Qwen nor sentence-transformer weights.

## Architecture

| Directory | Role |
| --- | --- |
| `frontend/` | React app for accident search, assessment, analytics, and research review |
| `backend/` | FastAPI endpoints for incidents, artifacts, assessments and annotation |
| `ml/` | Dataset keys and validation, rule-based extraction, retrieval and evaluation utilities |
| `notebooks/` | Kaggle research pipeline and checkpoint provenance |
| `scripts/` | Restore, startup, data preparation and evaluation commands |
| `docs/`, `tests/` | Methodology, screenshots and automated tests |

The app combines TF-IDF cosine scores with query-term overlap using reciprocal rank fusion. The Kaggle research pipeline also exported BM25 and sentence-transformer retrieval artifacts. The app rebuilds its lightweight retrieval state from the restored CSV on launch.

## Evaluation and results

| Verified operational result | Value |
| --- | ---: |
| OSHA records attempted | 4,847 |
| Direct Qwen2.5-3B-Instruct predictions | 4,823 |
| Repaired original Qwen outputs | 23 |
| Unresolved outputs | 1 |
| Usable outputs / extraction coverage | 4,846 / 99.979% |
| Kaggle GPU / peak allocated memory | Tesla T4 / 3.611 GiB |

Extraction coverage measures output availability. Three human evaluation tasks remain pending:

- A primary reviewer annotates all **150 panel-assigned records**.
- A second human independently annotates **50 of those records**.
- Human reviewers grade retrieval relevance across **20 benchmark queries**.

Final extraction accuracy, F1, reviewer agreement and retrieval ranking scores remain pending. AI-assisted evaluation, if performed, is provisional and separate from human ground truth. See the [evaluation protocol](docs/evaluation.md), [annotation guide](docs/annotation_guide.md), [annotation status](docs/evaluation-status/annotation_evaluation.json), and [retrieval status](docs/evaluation-status/retrieval_evaluation.json). The [multilingual adaptation design](docs/indian_site_adaptation.md) describes a proposed pilot for English, Hindi and Marathi near-miss reports.

Accident counts reflect historical reporting and lack worker-exposure denominators. Use cited reports to support toolbox talks alongside a qualified, site-specific risk assessment.

## Screenshots

![Model Evaluation page displaying the verified extraction run and pending human evaluation](docs/screenshots/evaluation-desktop.png)

![Methodology page showing the workflow and limitations](docs/screenshots/methodology-desktop.png)

## Verify

After restoration, use `python -m pip install -r requirements-test.txt`, `python -m pytest -q` and `npm --prefix frontend run build`. The optional Kaggle, chart and research dependencies are listed in `requirements-research.txt`. Docker Compose is an alternative after local restoration. See the [GitHub readiness report](docs/github-readiness.md) for release gates.

## AI assistance

OpenAI Codex assisted with implementation, documentation, packaging and verification. Qwen generated the saved extraction predictions. The repaired outputs retain separate provenance, and human evaluation is still required. See [AI usage](docs/ai_usage.md).

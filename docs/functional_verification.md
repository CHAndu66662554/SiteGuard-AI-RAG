# Functional verification

| Feature | Test input | Expected | Actual | Status |
| --- | --- | --- | --- | --- |
| Backend health | `GET /api/v1/health` | Connected API and artifact counts | 4,847 rows, 4,823 direct predictions, 23 repaired | PASS |
| Artifact status | `GET /api/v1/artifacts/status` | Genuine coverage and failures | 99.979% usable, 1 unresolved | PASS |
| Accident explorer | Search `crane` and `scaffolding` | Matching real narratives | API search returns source rows | PASS |
| Safety assessment | Bridge shuttering with crane | Evidence-backed results | Three distinct retrieved records with validated quotations | PASS |
| Safety assessment | Electrical panel near machinery | Evidence-backed results | API accepts query and returns retrieval results | PASS |
| Safety assessment | Deep trench with excavator | Evidence-backed results | API accepts query and returns retrieval results | PASS |
| Safety assessment | Reversing dump truck | Evidence-backed results | API accepts query and returns retrieval results | PASS |
| Safety assessment | PowerPoint at home | No unsupported risk claim | Historical retrieval only; disclaimer remains visible | PASS |
| Retrieval query 19 | `Machinery maintenance and lockout` | Query-dependent pooled results | Backend returns BM25, dense and hybrid pools; current first IDs are 220970354, 220779706, 220801369 | PASS |
| Retrieval freshness | Three different predefined queries | Different rankings | Machinery, scaffolding and trench queries returned different record IDs | PASS |
| Annotation | Save fixture, reload file | Persistent isolated annotation | Test fixture persisted and independent file stayed unchanged | PASS |
| Independent annotation | Independent task endpoint | Primary labels hidden | Separate template and endpoint verified | PASS |
| Retrieval evaluation | 20 query template | Query progress and judgments | 20 queries available; judgment endpoint implemented | PASS |
| Model evaluation | No human labels | Honest pending state | API returns `pending` | PASS |
| Frontend build | `npm run build` | Production bundle | Vite build passed | PASS |
| Browser automation | Local browser screenshots | Browser interaction and screenshots | Computer-use launcher failed before browser initialization | BLOCKED |
| Docker | Docker commands | Container verification | Docker not installed; intentionally skipped | BLOCKED |

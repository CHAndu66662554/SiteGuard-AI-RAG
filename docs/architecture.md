# Architecture

```mermaid
flowchart LR
  CSV[OSHA CSV] --> Prep[Validation and split]
  Prep --> Base[Rules and TF-IDF baseline]
  Prep --> LLM[Open-weight JSON extraction]
  Prep --> Ret[TF-IDF and query-term overlap with rank fusion]
  Ret --> API[FastAPI assessment API]
  API --> UI[React safety dashboard]
  Base --> Eval[Evaluation artifacts]
  LLM --> Eval
  Ret --> Eval
```

The local application reads portable CSV and JSONL files and serves the React build and API from one process. The Kaggle research pipeline also saves its BM25 rankings, dense embeddings and FAISS index. Optional Compose startup mounts the locally restored data and artifacts.

from dataclasses import dataclass
import re
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

@dataclass
class RetrievalResult:
    record_id: int
    score: float
    quote: str
    cause: str
    activity: str
    evidence_valid: bool

def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())

class HybridRetriever:
    def __init__(self, frame: pd.DataFrame, narrative_column: str = "Abstract Text", id_column: str = "summary_nr"):
        self.frame = frame.reset_index(drop=True).copy()
        self.narrative_column = narrative_column
        self.id_column = id_column
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1)
        self.matrix = self.vectorizer.fit_transform(self.frame[narrative_column].astype(str))
        self.documents = [set(_tokens(x)) for x in self.frame[narrative_column].astype(str)]

    def _sparse(self, query: str) -> np.ndarray:
        scores = cosine_similarity(self.vectorizer.transform([query]), self.matrix)[0]
        return np.argsort(-scores), scores

    def _bm25_like(self, query: str) -> np.ndarray:
        terms = set(_tokens(query))
        return np.array([len(terms & doc) / max(len(terms), 1) for doc in self.documents])

    def rank(self, query: str) -> dict[str, list[tuple[int, float]]]:
        order, dense_scores = self._sparse(query)
        sparse_scores = self._bm25_like(query)
        sparse_order = np.argsort(-sparse_scores)
        ranks = {}
        for rank, idx in enumerate(order):
            ranks[idx] = ranks.get(idx, 0) + 1 / (60 + rank + 1)
        for rank, idx in enumerate(sparse_order):
            ranks[idx] = ranks.get(idx, 0) + 1 / (60 + rank + 1)
        return {
            "bm25": [(int(idx), float(sparse_scores[idx])) for idx in sparse_order if sparse_scores[idx] > 0],
            "dense": [(int(idx), float(dense_scores[idx])) for idx in order if dense_scores[idx] > 0],
            "hybrid": [
                (int(idx), ranks[idx])
                for idx in sorted(ranks, key=ranks.get, reverse=True)
                if dense_scores[idx] > 0 or sparse_scores[idx] > 0
            ],
        }

    def search(self, query: str, k: int = 3, min_score: float = 0.01) -> list[RetrievalResult]:
        construction_terms = {"construction", "worker", "workers", "site", "building", "bridge", "crane", "trench", "excavation", "excavator", "electrical", "electrician", "panel", "machinery", "truck", "forklift", "scaffold", "roof", "concrete", "shuttering", "welding", "ladder", "pipeline", "road", "steel"}
        if not construction_terms.intersection(_tokens(query)):
            return []
        results = []
        for idx, score in self.rank(query)["hybrid"]:
            if score < min_score or len(results) == k:
                break
            row = self.frame.iloc[idx]
            quote = str(row[self.narrative_column])[:300]
            results.append(RetrievalResult(int(row[self.id_column]), score, quote, str(row.get("Event type", "unknown")), str(row.get("Construction End Use", "unknown")), quote in str(row[self.narrative_column])))
        return results

def validate_quote(frame: pd.DataFrame, record_id: int, quote: str) -> bool:
    rows = frame.loc[frame["summary_nr"] == record_id, "Abstract Text"]
    return bool(len(rows) and quote.strip() and quote.strip() in str(rows.iloc[0]))

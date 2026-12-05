from collections import Counter
import numpy as np

def multilabel_scores(expected: list[list[str]], predicted: list[list[str]]) -> dict[str, float]:
    tp = fp = fn = 0
    for gold, pred in zip(expected, predicted):
        g, p = set(gold), set(pred)
        tp += len(g & p)
        fp += len(p - g)
        fn += len(g - p)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1, "support": tp + fn}

def agreement(labels_a: list[str], labels_b: list[str]) -> dict[str, float | None]:
    if len(labels_a) != len(labels_b) or not labels_a:
        return {"percentage_agreement": None, "cohen_kappa": None}
    agreement_rate = sum(a == b for a, b in zip(labels_a, labels_b)) / len(labels_a)
    categories = sorted(set(labels_a) | set(labels_b))
    observed = agreement_rate
    expected = sum((labels_a.count(c) / len(labels_a)) * (labels_b.count(c) / len(labels_b)) for c in categories)
    kappa = (observed - expected) / (1 - expected) if expected < 1 else 1.0
    return {"percentage_agreement": observed, "cohen_kappa": kappa}

def retrieval_metrics(judgments: dict[int, set[int]], ranked: dict[int, list[int]], k: int = 3) -> dict[str, float]:
    precisions, hits, reciprocal, ndcgs = [], [], [], []
    for query_id, relevant in judgments.items():
        results = ranked.get(query_id, [])[:k]
        hit_positions = [i + 1 for i, rid in enumerate(results) if rid in relevant]
        precisions.append(sum(rid in relevant for rid in results) / k)
        hits.append(bool(hit_positions))
        reciprocal.append(1 / hit_positions[0] if hit_positions else 0.0)
        dcg = sum(1 / np.log2(i + 2) for i, rid in enumerate(results) if rid in relevant)
        ideal = sum(1 / np.log2(i + 2) for i in range(min(k, len(relevant))))
        ndcgs.append(dcg / ideal if ideal else 0.0)
    return {"precision_at_3": float(np.mean(precisions)) if precisions else 0.0, "hit_at_3": float(np.mean(hits)) if hits else 0.0, "mrr": float(np.mean(reciprocal)) if reciprocal else 0.0, "ndcg_at_3": float(np.mean(ndcgs)) if ndcgs else 0.0}

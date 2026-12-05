# Evaluation protocol

The final 150 panel records are reserved until extraction methods and prompts are frozen. The current `data/annotations/provisional_150.csv` is a development template, not a test result. Metrics are generated only from completed human labels and saved predictions.

The raw export has two duplicate-ID groups across five rows. The pipeline preserves these rows with an internal `record_key` while retaining the original `summary_nr`; future panel imports must resolve IDs against this mapping before leakage checks.

The genuine Qwen smoke and benchmark are execution checks, not final assignment evaluation: 10 and 100 development predictions were generated without human labels. Final field-wise metrics remain pending.

The full run produced 4,823 direct Qwen outputs. A later repair pass recovered 23 of the 24 original failures, leaving one unresolved. The 4,846 usable outputs measure extraction coverage. Human labels are needed to measure field accuracy.

Extraction metrics include field-wise multilabel precision, recall and F1, plus invalid JSON and unknown rates. Retrieval metrics use 20 queries with manually assigned relevance judgments and report Precision@3, Hit@3, MRR, nDCG@3, latency, citation validity and evidence coverage. No current human-dependent metric is reported.

The [annotation](evaluation-status/annotation_evaluation.json) and [retrieval](evaluation-status/retrieval_evaluation.json) status exports record pending evaluation. Operational checks and any future AI-assisted grades are reported separately from required human labels.

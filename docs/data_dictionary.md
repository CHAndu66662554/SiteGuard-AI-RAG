# Data dictionary

Source: Kaggle dataset `ruqaiyaship/osha-accident-and-injury-data-1517`.

`summary_nr` is the source record identifier. `Abstract Text` is the narrative used for extraction and retrieval. `Degree of Injury` and `Nature of Injury` describe coded injury outcomes. `Event type` is a coded event mechanism. `Construction End Use` is the coded construction context. The remaining columns are source-coded construction, human, environmental, task, hazard and fall fields. The measured source has 4,847 rows, 29 columns, 4,844 unique IDs, and narratives present for all rows.

The export contains two duplicate-ID groups across five rows: `220873897` and `220957740`. Their narratives are distinct fragments, not exact duplicates. The pipeline retains both rows with an internal `record_key` and `source_row`; the raw `summary_nr` remains the source identifier. Final test imports must resolve panel IDs against these duplicate groups explicitly.

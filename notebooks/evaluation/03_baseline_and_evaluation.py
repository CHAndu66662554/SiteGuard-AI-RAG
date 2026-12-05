import json
from pathlib import Path
import pandas as pd

def extract(text):
    low = text.lower()
    cause = ['fall_from_height'] if any(x in low for x in ['fell', 'ladder', 'scaffold', 'roof']) else ['unknown']
    return {'cause': cause, 'activity': ['unknown'], 'equipment': ['unknown'], 'missing_control': ['unknown'], 'evidence': [{'quote': text[:300]}], 'model_version': 'kaggle-development-fallback'}

source = next(iter(__import__('glob').glob('/kaggle/input/**/*.csv', recursive=True)))
frame = pd.read_csv(source)
out = Path('/kaggle/working/siteguard_baseline_predictions.jsonl')
rows = []
for row in frame.itertuples(index=False):
    item = extract(str(getattr(row, '_2')))
    rows.append({'record_id': int(getattr(row, 'summary_nr')), **item})
out.write_text('\n'.join(json.dumps(x) for x in rows), encoding='utf-8')
print({'predictions': len(rows), 'evaluation': 'pending human annotations'})

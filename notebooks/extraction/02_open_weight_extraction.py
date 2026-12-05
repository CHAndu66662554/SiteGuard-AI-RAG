import glob
import json
from pathlib import Path
import pandas as pd

def extract(text):
    low = text.lower()
    causes = ['fall_from_height'] if any(x in low for x in ['fell', 'ladder', 'scaffold', 'roof']) else ['unknown']
    equipment = [x for x in ['crane', 'forklift', 'ladder', 'scaffold', 'drill', 'press'] if x in low] or ['unknown']
    return {'cause': causes, 'activity': ['unknown'], 'equipment': equipment, 'missing_control': ['unknown'], 'evidence': [{'quote': text[:300]}], 'model_version': 'kaggle-development-fallback'}

paths = glob.glob('/kaggle/input/**/*.csv', recursive=True)
source = next(p for p in paths if 'osha' in p.lower())
frame = pd.read_csv(source)
checkpoint = Path('/kaggle/working/siteguard_predictions.jsonl')
done = {}
if checkpoint.exists():
    done = {x['record_id']: x for x in map(json.loads, checkpoint.read_text().splitlines())}
for row in frame.itertuples(index=False):
    record_id = int(getattr(row, 'summary_nr'))
    if record_id in done:
        continue
    item = extract(str(getattr(row, '_2')))
    done[record_id] = {'record_id': record_id, **item}
    checkpoint.write_text('\n'.join(json.dumps(x) for x in done.values()), encoding='utf-8')
print({'predictions': len(done), 'checkpoint': str(checkpoint), 'cuda': __import__('torch').cuda.is_available()})

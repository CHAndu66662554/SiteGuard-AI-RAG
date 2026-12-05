import glob
from pathlib import Path
import pandas as pd

paths = glob.glob('/kaggle/input/**/*.csv', recursive=True)
source = next(p for p in paths if 'osha' in p.lower())
frame = pd.read_csv(source)
frame['Abstract Text'] = frame['Abstract Text'].fillna('').astype(str).str.strip()
frame = frame[frame['Abstract Text'].ne('')].copy()
frame.to_csv('/kaggle/working/siteguard_development_records.csv', index=False)
frame[['summary_nr', 'Abstract Text']].head(150).assign(cause='', activity='', equipment='', missing_control='', status='pending').to_csv('/kaggle/working/siteguard_annotation_template.csv', index=False)
print({'rows': len(frame), 'columns': len(frame.columns), 'output': '/kaggle/working/siteguard_development_records.csv'})

import glob
from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def write_tables(frame, output):
    Path(output).mkdir(parents=True, exist_ok=True)
    frame['Event type'].value_counts().rename_axis('event_type').reset_index(name='count').to_csv(Path(output) / 'cause.csv', index=False)

class HybridRetriever:
    def __init__(self, frame):
        self.frame = frame.reset_index(drop=True)
        self.vectorizer = TfidfVectorizer(stop_words='english')
        self.matrix = self.vectorizer.fit_transform(self.frame['Abstract Text'].astype(str))
    def search(self, query):
        scores = cosine_similarity(self.vectorizer.transform([query]), self.matrix)[0]
        indexes = scores.argsort()[::-1][:3]
        return [{'record_id': int(self.frame.iloc[i]['summary_nr']), 'score': float(scores[i]), 'quote': str(self.frame.iloc[i]['Abstract Text'])[:300]} for i in indexes]

source = next(p for p in glob.glob('/kaggle/input/**/*.csv', recursive=True) if 'osha' in p.lower())
frame = pd.read_csv(source)
write_tables(frame, '/kaggle/working/siteguard_analytics')
retriever = HybridRetriever(frame)
for query in ['bridge pier shuttering at height with crane nearby', 'trench excavation']:
    print(query, retriever.search(query))
print({'records': len(frame), 'evaluation': 'pending 20 manual relevance judgments'})

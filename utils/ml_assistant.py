"""Experimental classifier trained only on authored synthetic examples."""
import json
import re
from pathlib import Path
from functools import lru_cache

DEPARTMENTS = dict(zip(['Academic/Classroom','Internet/Technology','Hostel','Electrical','Water/Plumbing','Cleanliness/Sanitation','Cafeteria/Mess','Transport','Parking','Security/Safety','Campus Infrastructure','Library','Medical/First Aid','Sports/Recreation','Other'], ['Academic Department','IT Department','Hostel Administration','Electrical Department','Maintenance Department','Housekeeping','Cafeteria/Mess','Transport Department','Administration','Security Department','Maintenance Department','Library','Medical Department','Administration','Other']))

@lru_cache(maxsize=1)
def model():
    from sklearn.pipeline import make_pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    data = json.loads((Path(__file__).resolve().parents[1]/'ml'/'training.json').read_text(encoding='utf-8'))
    texts, labels = zip(*[(s,k) for k, examples in data.items() for s in examples])
    return make_pipeline(TfidfVectorizer(ngram_range=(1,2)), LogisticRegression(max_iter=500, random_state=42)).fit(texts,labels)

def recommend(text):
    m = model()
    category = str(m.predict([text])[0]) if m[0].transform([text]).nnz else None
    urgent = bool(re.search(r'\b(fire|sparking|electric shock|gas leak|assault|immediate danger|unconscious)\b',text,re.I))
    return {'category':category,'department':DEPARTMENTS.get(category), 'urgent':urgent}

def similar(text, candidates):
    if not candidates: return []
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    try:
        matrix = TfidfVectorizer(ngram_range=(1,2)).fit_transform([text]+[s for _,s in candidates])
    except ValueError: return []
    scores = cosine_similarity(matrix[0],matrix[1:]).ravel()
    return [candidates[i][0] for i in sorted(range(len(scores)),key=lambda i:-scores[i])[:5] if scores[i]>=0.35]

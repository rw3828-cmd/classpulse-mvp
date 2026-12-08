"""Rebuild the offline model. Optional development dependency: scikit-learn."""
import csv
import json
import sys
from pathlib import Path
from collections import Counter

import sklearn
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from signals import SIGNALS, features, normalized


def train():
    with (ROOT / 'evaluation/development_audit.csv').open(newline='') as src:
        samples = [(r['text'], r['labels'].split()) for r in csv.DictReader(src)]
    gold = json.loads((ROOT / 'evaluation/reference_labels.json').read_text())
    with (ROOT / 'data/reflections.csv').open(newline='') as src:
        samples.extend((r['text'],gold[r['id']]) for r in csv.DictReader(src) if r['split']=='development')
    tokens = [features(normalized(t)) for t,_ in samples]
    freq = Counter(t for doc in tokens for t in doc)
    vectorizer = DictVectorizer()
    x = vectorizer.fit_transform([{t:1 for t in doc if freq[t] >= 2} for doc in tokens])
    models = [LogisticRegression(class_weight='balanced',C=1.5,max_iter=1000,random_state=1800).fit(
        x,[k in labs for _,labs in samples]) for k in SIGNALS]
    weights = {str(t):[round(float(m.coef_[0,j]),5) for m in models]
               for j,t in enumerate(vectorizer.get_feature_names_out())}
    model = dict(labels=SIGNALS, n_fit=len(samples), sklearn_version=sklearn.__version__,
                 intercept=[round(float(m.intercept_[0]),5) for m in models],
                 min_score=dict.fromkeys(SIGNALS,0.85),weights=weights)
    # Keep one term per line for a readable diff between model revisions.
    with (ROOT/'data/signal_weights.json').open('w') as out:
        out.write(json.dumps({k:v for k,v in model.items() if k!='weights'},indent=2)[:-1])
        out.write(', "weights": {\n')
        out.write(',\n'.join('  '+json.dumps(k)+': '+json.dumps(v) for k,v in weights.items()))
        out.write('\n}}\n')
    print(f'Trained {len(models)} classifiers on {len(samples)} comments and {len(weights)} features.')


if __name__ == '__main__':
    train()

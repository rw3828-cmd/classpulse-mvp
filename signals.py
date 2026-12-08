"""Portable local classifier. All learned weights and evidence patterns are shipped with the demo."""
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent / 'data'
RULES = json.loads((DATA / 'signal_rules.json').read_text())
MODEL_PATH = DATA / 'signal_weights.json'
SIGNALS = ('concept', 'application', 'pace', 'help', 'comprehension')
SENTENCES = r"(?<=[.!?;])\s+|,?\s+(?:but|yet|however)\s+|,\s+and\s+"
MODEL = json.loads(MODEL_PATH.read_text()) if MODEL_PATH.exists() else None


def normalized(text):
    return text.lower().replace('’', "'").replace('‘', "'").replace('–', '-').replace('—', '-')


def features(text):
    tokens = re.findall(r"[a-z]+(?:'[a-z]+)?|\?", text)
    return set(tokens) | {f'{a} {b}' for a, b in zip(tokens, tokens[1:])}


def score_text(text):
    scores = MODEL['intercept'][:]
    for token in sorted(features(text)):
        weights = MODEL['weights'].get(token)
        if weights:
            for i, weight in enumerate(weights):
                scores[i] += weight
    return dict(zip(SIGNALS, scores))


def classify(row):
    found = {}
    for part in re.split(SENTENCES, row['text']):
        quote = part.strip()
        text = normalized(quote)
        if not text:
            continue
        if re.search(RULES['attribution'], text) and re.search(RULES['quote'], text):
            continue
        text = re.sub(RULES['quote'], lambda m: ' ' if len(m[0].split()) > 2 else m[0][1:-1], text)
        if not text.strip():
            continue
        scores = score_text(text)
        def allowed(label):
            return not re.search(RULES['veto'][label], text)
        flags = {label for label in SIGNALS[:4] if allowed(label) and (
            any(re.search(pattern, text) for pattern in RULES[label]) or
            scores[label] >= MODEL['min_score'][label])}
        if re.search(RULES['recovered'], text):
            flags.discard('concept')
        if 'help' in flags and '?' in text and not re.search(RULES['concept'][0], text):
            if re.search(r'^(?:could|would|can|will|is there|any chance)', text):
                flags.discard('concept')
        if not flags and '?' not in text and allowed('comprehension'):
            topic_clues = [bool(re.search(x, text)) for x in RULES['knowledge'][row['topic']]]
            if (all(topic_clues) and re.search(RULES['reason'], text)) or (
                any(topic_clues) and scores['comprehension'] >= MODEL['min_score']['comprehension']):
                flags.add('comprehension')
        for label in sorted(flags):
            found.setdefault(label, quote)
    return [{'id': row['id'], 'label': k, 'quote': v} for k, v in sorted(found.items())]

"""Reproduce the public extract-selection diagnostic with an upstream CSV (no API key)."""
import argparse
import ast
import csv
import hashlib
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

REVISION = '6b4704bc01b30ca62393b544237ee66655ecad93'
SHA256 = '1714729fd0d44d93977a6b9d3ba70085a949e8127031ede36528142acd839f3b'
STOP = set("""a an and are as at be by can class confused confusing did do example for from get
how i in is it like me my not of on one or problem so some that the there this to was we were
what when which why with would most lecture understand still about think little more""".split())


def select(texts):
    # Score candidates by repeated content words, then penalize near-duplicate excerpts.
    terms = [set(re.findall(r'[a-z]{3,}', s.lower())) - STOP for s in texts]
    common = Counter(w for words in terms for w in words)
    def overlap(a,b):
        return len(a & b)/max(1,len(a | b))
    picked = []
    for _ in range(min(3,len(texts))):
        def score(i):
            words = terms[i]
            central = sum((common[w]-1) for w in words) / (max(1,len(words))**0.5 * len(terms))
            redundancy = max((overlap(words,terms[j]) for j in picked), default=0)
            return central - redundancy
        picked.append(max((i for i in range(len(texts)) if i not in picked), key=score))
    return picked


def norm(text):
    return ' '.join(re.findall(r"\w+", text.casefold()))


def coverage(texts, indices, refs):
    picks=[norm(texts[i]) for i in indices]
    hits=0
    for details in refs.values():
        phrases=[norm(p) for p in details['cluster_phrases'] if p.strip()]
        if any(p and (p == q or (len(p.split()) >= 4 and p in q)) for p in phrases for q in picks):
            hits+=1
    return hits


def run(path, output):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError('The source CSV differs from the pinned revision.')
    with path.open(encoding='utf-8-sig', newline='') as f:
        source=list(csv.DictReader(f))
    choices=[]; used=set()
    for i,row in enumerate(source):
        group=(row['course_anonyID'],row['semester'],row['lecture number'])
        texts=[line.strip() for line in row['reflections'].splitlines() if line.strip()]
        if 'confus' not in row['prompt'].lower() or len(texts)<10 or group in used:
            continue
        try:
            refs=ast.literal_eval(row['phrase summ with support'])
        except (SyntaxError,ValueError):
            continue
        if not isinstance(refs,dict) or not refs or not all(isinstance(v,dict) and isinstance(v.get('cluster_phrases'),list) for v in refs.values()):
            continue
        choices.append((i,group,texts,refs)); used.add(group)
    random.Random(1800).shuffle(choices)
    if len(choices)<60:
        raise ValueError('Insufficient eligible collections.')
    manifest=[]; details=[]
    for j,(idx,g,texts,refs) in enumerate(choices[:60]):
        split='development' if j<36 else 'validation' if j<48 else 'test'
        manifest.append(dict(row_index=idx,course=g[0],semester=g[1],lecture=g[2],split=split,n=len(texts)))
        if split=='test':
            details.append(dict(row_index=idx,reference_themes=len(refs),
                first_three_hits=coverage(texts,range(3),refs),
                ranked_three_hits=coverage(texts,select(texts),refs)))
    stats={k:sum(r[k] for r in details) for k in ('reference_themes','first_three_hits','ranked_three_hits')}
    output.mkdir(exist_ok=True,parents=True)
    with (output/'public_selection.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(manifest[0]));w.writeheader();w.writerows(manifest)
    (output/'public_results.json').write_text(json.dumps(dict(revision=REVISION,csv_sha256=SHA256,
        test_collections=len(details),totals=stats,by_collection=details),indent=2)+'\n')
    print(stats)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('csv',type=Path)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    a=parser.parse_args();run(a.csv,a.out)

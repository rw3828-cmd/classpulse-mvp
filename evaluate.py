"""Evaluate the fixed course split. Reference files are read only by the scorer."""
import argparse
import json
from collections import defaultdict
from analysis import LABELS, ROOT, analyze, groups, reflections


def score(engine, split):
    batches = defaultdict(list)
    for row in reflections(split):
        batches[row['topic']].append(row)
    predicted, found = defaultdict(set), {}
    for topic, batch in batches.items():
        entries = analyze(batch, engine)
        for e in entries:
            predicted[e['id']].add(e['label'])
        found[topic] = list(groups(batch, entries))
    gold = json.loads((ROOT / 'evaluation/reference_labels.json').read_text())
    ids = [r['id'] for b in batches.values() for r in b]
    per_label, errors = {}, []
    for label in LABELS:
        expected = {rid for rid in ids if label in gold[rid]}
        actual = {rid for rid in ids if label in predicted[rid]}
        tp, fp, fn = len(expected & actual), len(actual - expected), len(expected - actual)
        per_label[label] = dict(support=len(expected), tp=tp, fp=fp, fn=fn,
            precision=tp/(tp+fp) if tp+fp else None, recall=tp/(tp+fn) if tp+fn else None,
            f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)
    for rid in ids:
        if set(gold[rid]) != predicted[rid]:
            errors.append(dict(id=rid, expected=gold[rid], predicted=sorted(predicted[rid])))
    scores = [s['f1'] for s in per_label.values()]
    result = dict(engine=engine, split=split, n=len(ids),
            macro_f1=sum(scores)/len(scores) if None not in scores else None,
            per_label=per_label, errors=errors)
    if split == 'test':
        refs=json.loads((ROOT/'evaluation/reference_issues.json').read_text())
        total=sum(len(v) for v in refs.values())
        matches=sum(len(set(v)&set(found[t])) for t,v in refs.items())
        result['course_issues']=dict(matched=matches, expected=total,
            extra=sum(len(set(found[t])-set(v)) for t,v in refs.items()), recall=matches/total,
            found=found)
    return result

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--claude', action='store_true', help='Make paid API calls with explicit configuration')
    p.add_argument('--split', default='test', choices=['development','validation','test'])
    args = p.parse_args()
    engines = ['Claude baseline','Claude structured'] if args.claude else ['Keyword baseline','Original rules','Local classifier']
    print(json.dumps([score(e,args.split) for e in engines], indent=2))

"""Compare the published phrase rules and the local classifier; print metrics and per-row decisions."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from analysis import LABELS, analyze, groups

def ratio(num,den):
    return num/den if den else None

def evaluate(path):
    with path.open(newline='',encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    batches=defaultdict(list)
    for r in rows:
        r['reference']=sorted(r.pop('labels').split())
        batches[r['batch']].append(r)
    scores={}
    batch_rows=[]
    for batch,items in batches.items():
        inputs=[{k:r[k] for k in ('topic','id','text')} for r in items]
        record=dict(batch=batch, expected=sorted(k for k in LABELS if k!='comprehension' and
                      sum(k in r['reference'] for r in items)>=2))
        for engine in ('Original rules','Local classifier'):
            entries=analyze(inputs,engine)
            record[engine]=sorted(groups(inputs,entries))
            for r in items:
                r[engine]=sorted(e['label'] for e in entries if e['id']==r['id'])
        batch_rows.append(record)
    for engine in ('Original rules','Local classifier'):
        labels={}
        for k in LABELS:
            tp=sum(k in r['reference'] and k in r[engine] for r in rows)
            fp=sum(k not in r['reference'] and k in r[engine] for r in rows)
            fn=sum(k in r['reference'] and k not in r[engine] for r in rows)
            labels[k]=dict(tp=tp,fp=fp,fn=fn,f1=ratio(2*tp,2*tp+fp+fn))
        tp,fp,fn=(sum(v[t] for v in labels.values()) for t in ('tp','fp','fn'))
        cards_tp=sum(len(set(r['expected'])&set(r[engine])) for r in batch_rows)
        cards_fp=sum(len(set(r[engine])-set(r['expected'])) for r in batch_rows)
        cards_fn=sum(len(set(r['expected'])-set(r[engine])) for r in batch_rows)
        exact=sum(r['reference']==r[engine] for r in rows)
        scores[engine]=dict(n=len(rows),exact=exact,accuracy=exact/len(rows),macro_f1=sum(v['f1'] for v in labels.values())/len(labels),
            tp=tp,fp=fp,fn=fn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),
            labels=labels,card_tp=cards_tp,card_fp=cards_fp,card_fn=cards_fn)
    return dict(metrics=scores,batches=batch_rows,rows=rows)

if __name__=='__main__':
    path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'evaluation/new_evaluation.csv'
    print(json.dumps(evaluate(path),ensure_ascii=False,indent=2))

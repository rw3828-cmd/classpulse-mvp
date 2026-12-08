"""Refresh the standalone HTML data after training, editing rules or changing the starter batch."""
import json
import re
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from analysis import LABELS, NOTES, reflections, response_for
from signals import RULES, MODEL, SENTENCES
data=dict(notes=NOTES,labels=LABELS,rows=reflections(),actions={
    t:{l:response_for(t,l) for l in LABELS if l!='comprehension'} for t in NOTES},
    rules=RULES,model=MODEL,split=SENTENCES)
path=ROOT/'index.html'
text=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
result,n=re.subn(r'^const D=.*?;$',lambda _: 'const D='+text+';',path.read_text(),count=1,flags=re.M)
assert n==1
path.write_text(result)

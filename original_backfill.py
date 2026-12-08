"""Materialize the six all-wallet, aligned BTC snapshots from the frozen free-API replay."""
import hashlib,json,os,tempfile
from decimal import Decimal as D
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'hl_whale_data'; SRC=ROOT/'free-coverage-20261207a'/'validation.json'; OUT=ROOT/'backfill'/'original-20261207.json'
START=1796661000000; GRID=tuple(range(START,1796665500001,900000)); PIN='833a856f384a71e9c1c90b0ba935aa4731709761bc49a4393fe0036880a30443'
def aggregate(rr):
 if len(rr)!=100 or {r['i'] for r in rr}!=set(range(100)):raise ValueError('Incomplete or repeated wallet')
 keys={str(t) for t in GRID}
 for r in rr:
  if r['ok'] is not True or r['bad']!=0 or r['checks']<2 or set(r['bins'])!=keys:raise ValueError('Incomplete or unreconciled evidence')
 out=[]
 for t in GRID:
  vs=[D(r['bins'][str(t)]) for r in rr];
  if not all(x.is_finite() for x in vs):raise ValueError('Nonfinite position')
  out.append(dict(time=t//1000,net=str(sum(vs)),long=str(sum(x for x in vs if x>0)),short=str(-sum(x for x in vs if x<0)),active=sum(x!=0 for x in vs),count=len(vs)))
 return out
def run():
 data=SRC.read_bytes()
 if hashlib.sha256(data).hexdigest()!=PIN:raise ValueError('Frozen replay evidence changed')
 rows=aggregate(json.loads(data));OUT.parent.mkdir(exist_ok=True);encoded=json.dumps(rows,indent=2)+'\n'
 if OUT.exists():
  if OUT.read_text()!=encoded:raise ValueError('Existing archive differs')
 else:
  with tempfile.NamedTemporaryFile(mode='w',dir=OUT.parent,delete=False) as f:f.write(encoded);name=f.name
  try:os.link(name,OUT)
  finally:os.unlink(name)
 return rows
if __name__=='__main__':
 for r in run():print(r['time'],r['count'],r['net'])

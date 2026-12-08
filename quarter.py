"""UTC quarter-hour public positions. Raw records stay in private storage."""
import time,json,fcntl
from decimal import Decimal as D
from concurrent.futures import ThreadPoolExecutor
import hl_whales as hl
import rolling
ROOT=hl.ROOT/'quarters'
def slot(t):return int(t//900)
def totals(vals):
 vals=list(vals);return dict(short=str(-sum((v for v in vals if v<0),D(0)) or D(0)),long=str(sum((v for v in vals if v>0),D(0))),net=str(sum(vals,D(0))),active=sum(v!=0 for v in vals),count=len(vals))
def avg(series,end):
 return sum((D(series[k]) for k in range(end-95,end+1)),D(0))/96 if all(k in series for k in range(end-95,end+1)) else None
def collect():
 ROOT.mkdir(parents=True,exist_ok=True)
 with (ROOT/'collector.lock').open('a') as f:
  fcntl.flock(f,fcntl.LOCK_EX);start=time.time();k=slot(start);p=ROOT/f'{k}.json'
  if p.exists():return json.loads(p.read_text())
  cohorts={'original':hl.freeze(),'rolling':rolling.members(k//4)};assert all(len(set(a))==len(a)==100 for a in cohorts.values());ids=sorted(set().union(*cohorts.values()))
  with ThreadPoolExecutor(max_workers=3) as ex: rows={a:[v,t] for a,v,t in ex.map(hl.position,ids)}
  try:
   px=D(hl.get(hl.INFO,{'type':'allMids'})['BTC']); assert px.is_finite() and px>0;price=str(px);px_time=hl.utc(time.time())
  except Exception: price=px_time=None
  now=time.time(); assert slot(now)==k and now-start<240 and len(rows)==len(ids) and all(D(v).is_finite() and abs(now-t/1000)<300 for v,t in rows.values());prev=ROOT/f'{k-1}.json'; change=None
  if prev.exists():
   old=json.loads(prev.read_text());change=rolling.changes({a:D(old['positions'][a][0]) for a in old['cohorts']['rolling']},{a:D(rows[a][0]) for a in cohorts['rolling']});change={m:str(-D(v)) for m,v in change['net_short'].items()}
  rec=dict(slot=k,observed=hl.utc(now),price_usd=price,price_observed=px_time,cohorts=cohorts,positions=rows,change=change,totals={name:totals(D(rows[a][0]) for a in cohort) for name,cohort in cohorts.items()});rolling.save(p,rec);return rec
if __name__=='__main__':
 r=collect();print(r['observed'],r['price_usd'],r['totals'])

import audit_original_coverage as au
from decimal import Decimal as D
import json,csv,math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
h=au.h; ids=au.ids;end=au.end;root=au.root;first=au.census();near=max(x['lo'] for x in first if x['count']==2000);start=(near//900000+1)*900000
obs={a:[] for a in ids}
for p in h.ROOT.glob('[0-9]*.csv'):
 for r in csv.DictReader(p.open()):
  a=r['address'];t=int(r['state_time_ms']);
  if a in obs and near<=t<=end:obs[a].append((t,D(r['signed_btc'])))
for p in (h.ROOT/'quarters').glob('[0-9]*.json'):
 r=json.loads(p.read_text());
 for a in ids:
  v,t=r['positions'][a];
  if near<=t<=end:obs[a].append((t,D(v)))
def rangeget(a,lo,hi):
 fs=au.get(a,lo,hi)
 if len(fs)<2000:return len(fs),au.slim(fs)
 if hi==lo:raise ValueError('unsplittable')
 mid=(lo+hi)//2;c1,f1=rangeget(a,lo,mid);c2,f2=rangeget(a,mid+1,hi);return c1+c2,f1+f2
def calc(i):
 a=ids[i];x=first[i];p=root/(a+'.replay.json');lo=near+1
 if p.exists():hist=json.loads(p.read_text());assert hist['lo']==lo
 else:
  if x['count']<2000 or x['hi']>=end:n=None; fs=[z for z in x['btc'] if z[0]>=lo]
  else:n,fs=rangeget(a,lo,end)
  hist=dict(lo=lo,n=n,fs=fs);p.write_text(json.dumps(hist))
 fs=hist['fs'];obs[a].sort();assert len(obs[a])>=2;anchor,anchv=obs[a][-1];delta=lambda z:D(z[2])*(1 if z[1]=='B' else -1);v=anchv-sum((delta(z) for z in fs if z[0]<=anchor),D(0));initial=v
 badstarts=0
 for z in fs:
  if v!=D(z[3]):badstarts+=1
  v+=delta(z)
 checks=[initial+sum((delta(z) for z in fs if z[0]<=t),D(0))==w for t,w in obs[a]]
 bins={str(t):str(initial+sum((delta(z) for z in fs if z[0]<=t),D(0))) for t in range(start,end+1,900000)}
 return dict(i=i,n=hist['n'],fills=len(fs),checks=len(checks),ok=all(checks),bad=badstarts,bins=bins,first_count=x['count'])
with ThreadPoolExecutor(2) as ex: rr=list(ex.map(calc,range(len(ids))))
print('results',len(rr),'all check',sum(r['ok'] for r in rr),'start mismatches',sum(r['bad'] for r in rr),'BTC fills',sum(r['fills'] for r in rr),'snapshot comparisons',sum(r['checks'] for r in rr),'failed',[(r['i'],r['bad'],r['ok']) for r in rr if r['bad'] or not r['ok']]);print('earliest returned of limiter',h.utc(near/1000), 'covered',h.utc(start/1000),'to',h.utc(end/1000),'full clocks',len(rr[0]['bins']),'minutes since retained',round((end-near)/60000,2),'minutes earlier than first obs',round((min(t for os in obs.values() for t,_ in os)-near)/60000,2));print('limiting wallet retained after boundary',[(r['i'],r['n']) for r in rr if first[r['i']]['lo']==near]);(root/'validation.json').write_text(json.dumps(rr))

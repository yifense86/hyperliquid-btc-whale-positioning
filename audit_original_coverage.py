"""One-off, private free-API coverage audit. End all requests at the same clock."""
import time,json,gzip,sys,os,urllib.error
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
import hl_whales as h
root=h.ROOT/'free-coverage-20261207a';root.mkdir(exist_ok=True)
ids=h.freeze();assert len(ids)==len(set(ids))==100
clock=root/'clock.json'
if not clock.exists():clock.write_text(json.dumps(int(time.time()*1000)))
end=json.loads(clock.read_text()); anchor=json.loads(sorted(p for p in (h.ROOT/'quarters').glob('[0-9]*.json') if int(p.stem)*900000<=end)[-1].read_text()); assert all(anchor['positions'][a][1]<=end for a in ids)
def get(a,lo,hi):
 for n in range(4):
  try:
   f=h.get(h.INFO,{'type':'userFillsByTime','user':a,'startTime':lo,'endTime':hi,'aggregateByTime':False});assert isinstance(f,list) and len(f)<=2000 and all(lo<=z['time']<=hi for z in f);assert all(i['time']<=j['time'] for i,j in zip(f,f[1:]));return f
  except urllib.error.HTTPError as e:
   if e.code not in (429,502,503,504) or n==3:raise
   time.sleep(5*2**n)
def slim(f):return [[x['time'],x['side'],x['sz'],x['startPosition'],x['tid']] for x in f if x['coin']=='BTC']
def first(a):
 p=root/(a+'.json');
 if not p.exists():
  f=get(a,0,end);p.write_text(json.dumps(dict(count=len(f),lo=f[0]['time'] if f else None,hi=f[-1]['time'] if f else None,btc=slim(f))))
 return json.loads(p.read_text())
def census():
 with ThreadPoolExecutor(2) as ex:firsts=list(ex.map(first,ids))
 capped=[(x['lo'],i) for i,x in enumerate(firsts) if x['count']==2000];print('asof',h.utc(end/1000),'complete',len(firsts),'initial page saturated',len(capped),'zero responses',sum(not x['count'] for x in firsts));print('latest saturated oldest',[(h.utc(t/1000),i) for t,i in sorted(capped,reverse=True)[:8]]);return firsts
if __name__=='__main__':census()

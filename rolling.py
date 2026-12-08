"""Daily UTC top 100 with separate, attributable rolling hourly snapshots."""
import csv,json,time,re,fcntl
from decimal import Decimal as D
from concurrent.futures import ThreadPoolExecutor
import hl_whales as hl
ROOT=hl.ROOT/'rolling'

def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True); q=p.with_suffix('.tmp');q.write_text(json.dumps(v,separators=(',',':')));q.replace(p)

def members(hour):
    p=ROOT/'members'/(hl.utc(hour*3600)[:10]+'.json')
    if not p.exists():
        rows=hl.get(hl.LB)['leaderboardRows']; valid={}
        for r in rows:
            a=r['ethAddress'].lower();v=D(str(r['accountValue']))
            if not re.fullmatch('0x[0-9a-f]{40}',a) or not v.is_finite():raise ValueError('Invalid leaderboard row')
            valid[a]=max(valid.get(a,v),v)
        ids=sorted(valid,key=lambda a:(-valid[a],a))[:100]
        if len(ids)!=100:raise ValueError('Incomplete rank list')
        save(p,{'selected_at':hl.utc(time.time()),'members':ids})
    return json.loads(p.read_text())['members']

def measures():return {'shorts':lambda x:max(-x,D(0)),'longs':lambda x:max(x,D(0)),'net_short':lambda x:-x}
def changes(old,new):
    out={}
    for k,f in measures().items():
        same=sum(f(new[a])-f(old[a]) for a in new.keys()&old.keys()); enter=sum(f(new[a]) for a in new.keys()-old.keys()); leave=-sum(f(old[a]) for a in old.keys()-new.keys()); total=sum(map(f,new.values()))-sum(map(f,old.values()));assert total==same+enter+leave
        out[k]=dict(zip(('same_wallet_change','entrants','exits','total_change'),map(str,(same,enter,leave,total))))
    return out

def snapshot(h):
    p=ROOT/'hours'/f'{h}.json';prev=p.with_name(f'{h-1}.json');ids=members(h)
    if not p.exists():
        started=time.time(); rows={};base=hl.ROOT/f'{h}.csv'
        if base.exists():
            with base.open() as f:
                for r in csv.DictReader(f):
                    if r['address'] in ids and abs(started-int(r['state_time_ms'])/1000)<120: rows[r['address']]=[r['signed_btc'],int(r['state_time_ms'])]
        with ThreadPoolExecutor(max_workers=3) as pool:
            for a,v,t in pool.map(hl.position,[a for a in ids if a not in rows]): rows[a]=[v,t]
        now=time.time();times=[v[1]/1000 for v in rows.values()];
        if len(rows)!=100 or int(now//3600)!=h or any(abs(t-now)>300 for t in times) or max(times)-min(times)>240:raise ValueError('Incomplete or stale snapshot')
        new={a:D(v[0]) for a,v in rows.items()}; old={a:D(v[0]) for a,v in json.loads(prev.read_text())['positions'].items()} if prev.exists() else None
        save(p,{'hour':h,'observed':hl.utc(now),'positions':rows,'totals':{k:str(sum(map(f,new.values()))) for k,f in measures().items()},'change':changes(old,new) if old is not None else None,'joined':sorted(new.keys()-old.keys()) if old is not None else None,'left':sorted(old.keys()-new.keys()) if old is not None else None})
    return json.loads(p.read_text())

if __name__=='__main__':
    ROOT.mkdir(exist_ok=True)
    with (ROOT/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX); s=snapshot(int(time.time()//3600));print('Rolling 100:',s['totals'],'Hourly net-short attribution:',(s['change'] or {}).get('net_short','no consecutive prior sample'))

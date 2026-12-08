"""Public BTC perp watchlist. Python 3.9+, standard library, read-only. Run once or with --watch."""
import argparse, csv, json, re, time, urllib.request
from datetime import datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from statistics import mean
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent / 'hl_whale_data'
LB = 'https://stats-data.hyperliquid.xyz/Mainnet/leaderboard'
INFO = 'https://api.hyperliquid.xyz/info'
def get(url, body=None):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type':'application/json','User-Agent':'Public-BTC-position-watch/1.0'})
    with urllib.request.urlopen(req, timeout=45) as stream: return json.load(stream)
def utc(t): return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec='seconds')
def freeze():
    p = ROOT / 'cohort.json'
    if not p.exists():
        rows = sorted(get(LB)['leaderboardRows'], key=lambda r: D(r['accountValue']), reverse=True)
        addrs = list(dict.fromkeys(r['ethAddress'].lower() for r in rows))[:100]
        if len(addrs)!=100 or not all(re.fullmatch('0x[0-9a-f]{40}', a) for a in addrs): raise ValueError('Invalid leaderboard')
        with p.open('x') as f: json.dump({'selected_at_utc':utc(time.time()),'rank':'reported accountValue descending; top 100 distinct leaderboard addresses','addresses':addrs}, f, indent=2)
    with p.open() as f: return json.load(f)['addresses']
def position(a):
    v=get(INFO,{'type':'clearinghouseState','user':a}); rows=v['assetPositions']; assert isinstance(rows,list)
    matches=[D(x['position']['szi']) for x in rows if x['position']['coin']=='BTC']; assert len(matches)<=1
    return a,str(matches[0] if matches else D(0)),v['time']
def sample(addrs):
    started=time.time(); hour=int(started//3600); dest=ROOT / f'{hour}.csv'
    if dest.exists(): print('Already sampled this UTC hour.',flush=True); return hour
    with ThreadPoolExecutor(max_workers=3) as pool: rows=list(pool.map(position,addrs))
    end=time.time()
    if int(end//3600)!=hour or end-started>240: raise ValueError('Sampling window too wide; no sample saved')
    if any(abs(float(ms)/1000-end)>300 for _,_,ms in rows): raise ValueError('Stale account state; no sample saved')
    tmp=dest.with_suffix('.partial');
    with tmp.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['address','signed_btc','state_time_ms']);w.writerows(rows)
    tmp.replace(dest); return hour
def result(h,addrs):
    p=ROOT/f'{h}.csv'
    if not p.exists(): return None
    with p.open(newline='') as f: rows=list(csv.DictReader(f))
    if len(rows)!=len(addrs) or {r['address'] for r in rows}!=set(addrs):raise ValueError('Cohort mismatch')
    s=[D(r['signed_btc']) for r in rows];short=-sum(x for x in s if x<0);long=sum(x for x in s if x>0);return short,long,short-long

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--watch',action='store_true');args=parser.parse_args();ROOT.mkdir(exist_ok=True);addrs=freeze()
    while True:
        try:
            h=sample(addrs);short,long,net=result(h,addrs); print(f'{utc(h*3600)} hour | shorts {short:,.3f} | longs {long:,.3f} | shorts minus longs {net:+,.3f} BTC',flush=True)
            vals=[result(h-i,addrs) for i in range(48)]
            if all(v is not None for v in vals[:24]):
                today=mean(v[2] for v in vals[:24]); print(f'24-hour hourly-sample average {today:+,.3f} BTC',flush=True)
                if all(v is not None for v in vals[24:]):print(f'Change vs preceding 24-hour average {today-mean(v[2] for v in vals[24:]):+,.3f} BTC',flush=True)
        except Exception as e:
            if not args.watch: raise
            print('Missing hour; not counted as zero:',e,flush=True)
        if not args.watch:break
        time.sleep(max(1,3600-time.time()%3600+3))
if __name__=='__main__': main()

"""Render a standalone aggregate-only dashboard without publishing raw wallet data."""
from pathlib import Path
import json,csv
from decimal import Decimal as D
from datetime import datetime,timezone
import hl_whales as hl
from rolling import ROOT
OUT=Path(__file__).parent/'dashboard'/'index.html'
def show(x):return f'{D(x):,.2f}' if x is not None else '—'
def build():
    series={}
    for p in sorted(hl.ROOT.glob('[0-9]*.csv'))[-168:]:
        rows=list(csv.DictReader(p.open()));v=[D(r['signed_btc']) for r in rows];series[int(p.stem)]={'Fixed':[sum(-x for x in v if x<0),sum(x for x in v if x>0),-sum(v),sum(x!=0 for x in v)]}
    for p in sorted((ROOT/'hours').glob('*.json'))[-168:]:
        r=json.loads(p.read_text());v=r['totals']; series.setdefault(r['hour'],{})['Rolling']=[v['shorts'],v['longs'],v['net_short'],sum(D(x[0])!=0 for x in r['positions'].values())];series[r['hour']]['change']=r['change']
    h=max(series);now=series[h];label=lambda h:hl.utc(h*3600)[:16].replace('T',' ');compare=''.join('<tr><th>'+title+'</th>'+''.join('<td>'+show((now.get(c) or [None]*4)[i])+'</td>' for c in ['Rolling','Fixed'])+'</tr>' for i,title in enumerate(['Gross shorts · BTC','Gross longs · BTC','Net short · BTC','Wallets with BTC exposure']))
    ch=now.get('change');attr='Waiting for two consecutive rolling snapshots.' if not ch else 'Same wallets: '+show(ch['net_short']['same_wallet_change'])+' BTC &nbsp; / &nbsp; Entrants: '+show(ch['net_short']['entrants'])+' BTC &nbsp; / &nbsp; Exits: '+show(ch['net_short']['exits'])+' BTC. Positive values increase net shorts.'
    history=''.join('<tr><th>'+label(k)+'</th>'+''.join('<td>'+show(series[k][c][2] if c in series[k] else None)+'</td>' for c in ['Rolling','Fixed'])+'</tr>' for k in sorted(series,reverse=True)[:168]);html='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BTC positioning · Indicator monitor</title><style>*{box-sizing:border-box}body{background:#101716;color:#e8efea;font:16px/1.5 Arial,sans-serif;margin:0}main{max-width:850px;margin:auto;padding:clamp(16px,4vw,42px)}header{border-bottom:1px solid #40544d;padding-bottom:16px}small{color:#8bdcb6;letter-spacing:.1em}h1{font-size:clamp(25px,4vw,38px);margin:8px 0}h2{font-size:20px;margin:28px 0 6px}p{color:#bccbc3}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:9px 2px;border-bottom:1px solid #33423c}th:first-child{text-align:left;font-weight:normal}thead{color:#8bdcb6}details{margin:24px 0}summary{cursor:pointer;padding:9px 0}footer{font-size:14px;color:#a0b0a7}</style><main><header><small>INDICATOR MONITOR / HYPERLIQUID</small><h1>BTC whale positioning</h1><p>Hourly snapshots · Latest sample hour: STAMP UTC</p></header><h2>Position comparison</h2><table><thead><tr><th>Measure</th><th>Rolling 100</th><th>Fixed 100</th></tr></thead><tbody>COMPARE</tbody></table><h2>What changed since last hour?</h2><p>ATTR</p><details open><summary>Net-short history · BTC</summary><table><thead><tr><th>Sample hour (UTC)</th><th>Rolling</th><th>Fixed</th></tr></thead><tbody>HISTORY</tbody></table></details><footer>Net short = shorts minus longs. The fixed group keeps its original wallets. The rolling group ranks the public leaderboard by account value once per UTC day. A dash means no sample, not zero. Positions on this venue can hedge holdings elsewhere.</footer></main></html>'''.replace('STAMP',label(h)).replace('COMPARE',compare).replace('ATTR',attr).replace('HISTORY',history)
    OUT.parent.mkdir(exist_ok=True);tmp=OUT.with_suffix('.tmp');tmp.write_text(html);tmp.replace(OUT)
if __name__=='__main__':build()

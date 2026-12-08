"""Self-contained HTML and an aggregate-only same-origin update marker."""
from pathlib import Path
import json,csv,datetime
from decimal import Decimal as D
import quarter as q
import hl_whales as hl
import rolling
BASE=Path(__file__).parent; DEST=BASE/'dashboard';fmt=lambda x:f'{D(x):,.2f}' if x is not None else '—'
def build():
 import candles
 data={k:candles.load(k) for k in ('15m','1d')}
 files=sorted(q.ROOT.glob('[0-9]*.json')); recs=[json.loads(p.read_text()) for p in files];last=recs[-1];rows=[]
 for p in sorted(hl.ROOT.glob('[0-9]*.csv')):
  with p.open() as f:v=list(csv.DictReader(f))
  rows.append([max(int(x['state_time_ms']) for x in v)//1000,float(sum(D(x['signed_btc']) for x in v)),None,None,'legacy'])
 for p in sorted((rolling.ROOT/'hours').glob('*.json')):
  r=json.loads(p.read_text());rows.append([int(datetime.datetime.fromisoformat(r['observed']).timestamp()),None,-float(r['totals']['net_short']),None,'legacy'])
 for r in recs:rows.append([int(datetime.datetime.fromisoformat(r['observed']).timestamp()),float(r['totals']['original']['net']),float(r['totals']['rolling']['net']),float(r['price_usd']) if r['price_usd'] else None,'15m'])
 from original_backfill import OUT
 if OUT.exists():
  rows.extend([r['time'],float(r['net']),None,None,'replay'] for r in json.loads(OUT.read_text()))
 rows.sort(key=lambda row:row[0]); cols=['original','rolling'];t=last['totals'];title=['Original 100 wallets','Rolling 100 Wallets'];h=''.join('<th>'+x+'</th>' for x in title);body=''
 for text,key in [('Gross shorts · BTC','short'),('Gross longs · BTC','long'),('Net positioning · BTC','net'),('Wallets with BTC positioning','active')]:
  body+='<tr><th>'+text+'</th>'+''.join('<td>'+(f'{t[c][key]}/{t[c]["count"]}' if key=='active' else fmt(t[c][key]))+'</td>' for c in cols)+'</tr>'
 day=[q.avg({r['slot']:r['totals'][c]['net'] for r in recs},last['slot']) for c in cols];body+='<tr><th>24h average net · BTC</th>'+''.join('<td>'+fmt(x)+'</td>' for x in day)+'</tr>'
 change=last['change'];change='Waiting for two consecutive 15-minute readings.' if change is None else 'Same wallets: '+fmt(change['same_wallet_change'])+' BTC · Wallets joining: '+fmt(change['entrants'])+' BTC · Wallets leaving: '+fmt(change['exits'])+' BTC.'
 hist=''.join('<tr><th>'+hl.utc(a)[5:16].replace('T',' ')+(' · reconstructed' if kind=='replay' else ' · observed')+'</th><td>'+fmt(b)+'</td><td>'+fmt(c)+'</td><td>'+fmt(d)+'</td></tr>' for a,b,c,d,kind in reversed(rows[-672:])); vendor=BASE/'vendor';lib=(vendor/'lightweight-charts.standalone.production.js').read_text();license=(vendor/'LICENSE').read_text();template=(BASE/'monitor.template.html').read_text();html=template.replace('@@CHART_JS@@',(BASE/'candle_chart.js').read_text()).replace('@@CANDLES@@',json.dumps(data,separators=(',',':'),allow_nan=False)).replace('@@VERSION@@',str(last['slot'])).replace('@@TIME@@',last['observed'].replace('T',' ')[:19]+' UTC').replace('@@HEAD@@',h).replace('@@BODY@@',body).replace('@@HIST@@',hist).replace('@@PRICE@@',fmt(last['price_usd'])).replace('@@CHANGE@@',change).replace('@@ROWS@@',json.dumps(rows)).replace('@@LICENSE@@',license).replace('@@VENDOR@@',lib);DEST.mkdir(exist_ok=True);tmp=DEST/'index.partial';tmp.write_text(html);tmp.replace(DEST/'index.html');rolling.save(DEST/'latest.json',{'slot':last['slot']})
if __name__=='__main__':build()

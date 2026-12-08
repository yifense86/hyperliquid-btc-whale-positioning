import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json,sys,types
import quarter_page as page

class CandlePage(unittest.TestCase):
 def test_price_bars_and_position_samples_remain_distinct(self):
  history={'15m':[[900,10,14,8,12]],'1d':[[0,7,15,5,12]]}
  with TemporaryDirectory() as d, patch.object(page,'DEST',Path(d)), patch.object(page.q,'ROOT',Path(d)), patch.dict(sys.modules,{'candles':types.SimpleNamespace(load=history.__getitem__)}):
   # Synthetic aggregate record: the test does not require production wallet data.
   totals={'net':'2','long':'3','short':'1','active':2,'count':100}
   record={'slot':1,'observed':'1970-01-01T00:15:00+00:00','price_usd':'12','change':None,'totals':{'original':totals,'rolling':totals}}
   (Path(d)/'1.json').write_text(json.dumps(record))
   page.build();s=(Path(d)/'index.html').read_text()
   self.assertIn('L.CandlestickSeries',s)
   self.assertIn('id="ohlc"',s)
   packed=s.split('id="ohlc">',1)[1].split('</script>',1)[0];self.assertEqual(json.loads(packed),history)
   self.assertNotIn('@@',s)

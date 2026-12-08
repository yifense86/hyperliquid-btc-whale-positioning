import unittest, tempfile, json
from pathlib import Path
from decimal import Decimal as D
from unittest.mock import patch
import importlib.util
class RollingTest(unittest.TestCase):
 def test_incoming_short_not_mistaken_for_new_short(self):
  self.assertIsNotNone(importlib.util.find_spec('rolling'), 'rolling tracker not implemented')
  import rolling as r
  a=r.changes({'stay':D('-3'),'leave':D('2')},{'stay':D('-4'),'enter':D('-500')})
  self.assertEqual(a['net_short'],{'same_wallet_change':'1','entrants':'500','exits':'2','total_change':'503'})
  self.assertEqual(a['shorts']['same_wallet_change'],'1');self.assertEqual(a['longs']['exits'],'-2')
 def test_numeric_rank_and_freeze_daily(self):
  import rolling as r
  rows=[{'ethAddress':f'0x{x:040x}','accountValue':str(x)} for x in range(101)]
  with tempfile.TemporaryDirectory() as t, patch.object(r,'ROOT',Path(t)), patch.object(r.hl,'get',return_value={'leaderboardRows':rows}) as get:
   a=r.members(499073); self.assertEqual(len(a),100); self.assertEqual(a[0],rows[-1]['ethAddress']); self.assertEqual(a,r.members(499074)); self.assertEqual(get.call_count,1)
   rows.append({'ethAddress':'0x'+'a'*40,'accountValue':'1000'}); b=r.members(499097);self.assertEqual(b[0],rows[-1]['ethAddress']);self.assertEqual(get.call_count,2);self.assertEqual(r.members(499073),a)
if __name__=='__main__': unittest.main()

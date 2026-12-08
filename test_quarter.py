import unittest,importlib.util
from decimal import Decimal as D
class Quarter(unittest.TestCase):
 def test_signed_position_and_count(self):
  self.assertIsNotNone(importlib.util.find_spec('quarter'), 'missing quarter-hour collector')
  from quarter import totals,slot
  self.assertEqual(totals([D('-5'),D('1'),D('0')]),{'short':'5','long':'1','net':'-4','active':2,'count':3});self.assertEqual(slot(3600+899),4);self.assertEqual(slot(3600+900),5)
 def test_day_average_requires_complete_quarters(self):
  from quarter import avg
  self.assertIsNone(avg({i:'1' for i in range(1,96)},95)); self.assertEqual(avg({i:'1' for i in range(96)},95),D('1'))

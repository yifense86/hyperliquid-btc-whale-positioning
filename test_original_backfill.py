import unittest
from copy import deepcopy
class OriginalBackfill(unittest.TestCase):
 def test_complete_grid_only(self):
  from original_backfill import aggregate,GRID,START
  rows=[dict(i=i,checks=5,ok=True,bad=0,bins={str(t):str(i-1) for t in GRID}) for i in range(100)]
  out=aggregate(rows);self.assertEqual(len(out),6);self.assertEqual(out[0]['time'],START//1000);self.assertEqual(out[0]['net'],'4850');self.assertEqual(out[0]['active'],99)
  for change in [lambda rr:rr.pop(),lambda rr:rr[-1].update(i=0),lambda rr:rr[0]['bins'].pop(str(START)),lambda rr:rr[0].update(ok=False)]:
   r=deepcopy(rows);change(r)
   with self.assertRaises(ValueError):aggregate(r)

import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from budget import Budget, BudgetError

class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'ledger.sqlite'
        self.b = Budget(self.path, total=100, per_reel=60, per_call=40)
    def test_restart_and_duplicate(self):
        self.b.reserve('a','r1',40)
        b = Budget(self.path,total=100,per_reel=60,per_call=40)
        self.assertEqual(b.spent_or_reserved(),40)
        with self.assertRaises(BudgetError): b.reserve('a','r1',40)
        with self.assertRaises(BudgetError): b.reserve('b','r1',21)
    def test_settlement(self):
        self.b.reserve('a','r1',40)
        self.b.settle('a',10)
        self.assertEqual(self.b.spent_or_reserved(),10)
        with self.assertRaises(BudgetError): self.b.settle('a',0)
    def test_unknown_outcome_keeps_reservation(self):
        self.b.reserve('a','r1',40)
        self.b.reserve('b','r2',40)
        with self.assertRaises(BudgetError): self.b.reserve('c','r3',21)
    def test_overrun_halts(self):
        self.b.reserve('a','r1',10)
        with self.assertRaises(BudgetError): self.b.settle('a',11)
        self.assertEqual(self.b.spent_or_reserved(),11)
        with self.assertRaises(BudgetError): self.b.reserve('b','r2',1)
    def test_concurrent_reservations(self):
        def attempt(i):
            try: self.b.reserve(str(i),str(i),40); return True
            except BudgetError: return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt,range(12))),2)
        self.assertEqual(self.b.spent_or_reserved(),80)
    def test_no_negative_or_excess_reservation(self):
        for cost in (-1,0,41,1.0,True):
            with self.assertRaises(BudgetError): self.b.reserve('a','r',cost)
if __name__=='__main__': unittest.main()

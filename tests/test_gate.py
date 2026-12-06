import unittest
from frontierbridge.gate import Result, compare

class GateTest(unittest.TestCase):
    def setUp(self):
        # Synthetic fixtures for unit tests only, not model benchmark data.
        self.a = [Result(str(i), i < 10, 1.0) for i in range(20)]
        self.b = [Result(str(i), True, 1.0) for i in range(20)]
    def test_accept(self):
        d = compare(self.a, self.b)
        self.assertTrue(d.accepted)
        self.assertEqual(d.uplift, .5)
    def test_equal_rejected(self): self.assertFalse(compare(self.a, self.a).accepted)
    def test_cost_rejected(self): self.assertFalse(compare(self.a, [Result(r.task_id, True, 4.0) for r in self.b]).accepted)
    def test_critical_rejected(self): self.assertFalse(compare(self.a, [Result(r.task_id, True, 1.0, True) for r in self.b]).accepted)
    def test_missing_pair(self):
        with self.assertRaises(ValueError): compare(self.a, self.b[:-1])
    def test_duplicate(self):
        with self.assertRaises(ValueError): compare(self.a, self.b + self.b[:1])
    def test_bad_cost(self):
        with self.assertRaises(ValueError): compare(self.a, [Result(r.task_id, True, float('nan')) for r in self.b])
    def test_small_sample(self): self.assertFalse(compare(self.a[:5], self.b[:5]).accepted)
    def test_zero_success(self): self.assertFalse(compare([Result(str(i), False, 1) for i in range(20)], self.b).accepted)
    def test_invalid_threshold(self):
        with self.assertRaises(ValueError): compare(self.a, self.b, alpha=0)

import unittest

import numpy as np

from run import make_demand, on_time, simulate


class TestSimulator(unittest.TestCase):
    def test_hand_worked_example(self):
        # One picker, one packer. Two orders at t=0, pick 10 min each, pack 5 min each.
        # Order 1: picked 10, packed 15. Order 2: picked 20, packed 25.
        demand = (np.array([0., 0.]), np.array([10., 10.]), np.array([5., 5.]))
        done, _ = simulate(demand, 1, 1)
        self.assertEqual(list(done), [15., 25.])

    def test_every_order_finishes_after_it_arrives(self):
        demand = make_demand(1)
        done, history = simulate(demand, 14, 8)
        self.assertTrue((done >= demand[0] + demand[1] + demand[2] - 1e-9).all())
        self.assertEqual(tuple(history[-1, 1:]), (0, 0))

    def test_more_workers_never_hurt(self):
        demand = make_demand(2)
        self.assertGreaterEqual(on_time(demand, 18, 11), on_time(demand, 12, 7))


if __name__ == "__main__":
    unittest.main()

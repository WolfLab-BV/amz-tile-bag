"""python3 -m unittest test_bag.py"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bag  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def vectors(kind):
    with open(os.path.join(HERE, "vectors.txt"), encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if parts and parts[0] == kind:
                yield int(parts[1]), parts[2:]


class Bag(unittest.TestCase):
    def test_the_bag_holds_71_tiles(self):
        self.assertEqual(sum(count for _, count, _ in bag.TILES), 71)
        self.assertEqual(len(bag.TILES), 24)

    def test_the_generator_gives_the_known_outputs(self):
        for seed, expected in vectors("rng"):
            rng = bag.Rng(seed)
            self.assertEqual([rng.next_u64() for _ in expected], [int(v) for v in expected])

    def test_each_seed_deals_its_known_order(self):
        for seed, expected in vectors("bag"):
            order = [bag.TILES[t][0] for t in bag.bag_order(seed)]
            self.assertEqual(order, expected, f"seed {seed}")

    def test_a_record_matches_its_seed_with_tiles_set_aside(self):
        order = bag.bag_order(42)
        moves = [
            {"ply": 0, "tile": order[0], "setAside": []},
            {"ply": 1, "tile": order[1], "setAside": [order[3], order[2]]},
            {"ply": 2, "tile": order[4], "setAside": []},
        ]
        self.assertEqual(bag.check(order, {"moves": moves}), [])

    def test_a_record_from_another_seed_fails(self):
        order = bag.bag_order(42)
        other = bag.bag_order(43)
        moves = [{"ply": i, "tile": t, "setAside": []} for i, t in enumerate(other)]
        self.assertNotEqual(bag.check(order, {"moves": moves}), [])


if __name__ == "__main__":
    unittest.main()

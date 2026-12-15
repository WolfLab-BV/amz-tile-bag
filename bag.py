"""Replays the tile bag of an AlphaMeeple Zero game from its seed.

    python3 bag.py 799194603089823369
    python3 bag.py 799194603089823369 --check game.json

The first form prints the order the 71 tiles come out of the bag. The second also checks
that order against a game record from the API (GET /api/v1/games/{id}), move by move.

Each draw picks uniformly among the tiles still in the bag, using xoshiro256++ seeded
through SplitMix64. This is the engine's algorithm line for line, and the engine's test
suite fails if the two ever disagree.
"""

import json
import sys

MASK = (1 << 64) - 1

# The 71 tiles of the bag (the start tile, a city cap with a straight road, is on the board
# before play and is never drawn), in the engine's order. A tile's number here is its `tile`
# in the API. The order matters: a draw counts through the tiles left in this order.
TILES = [
    ("FFFF.M", 4, "monastery"),
    ("FFFR.M", 2, "monastery with road"),
    ("RFRF.R", 8, "straight road"),
    ("RRFF.R", 9, "road curve"),
    ("RRRF.V", 4, "three-way crossing"),
    ("RRRR.V", 1, "four-way crossing"),
    ("CFFF.F", 5, "city cap"),
    ("CFCF.F", 3, "two opposite city caps"),
    ("CFCF.C", 1, "city tube"),
    ("CFCF.C+s", 2, "city tube, shield"),
    ("CCFF.F", 2, "two adjacent city caps"),
    ("CCFF.C", 3, "city corner"),
    ("CCFF.C+s", 2, "city corner, shield"),
    ("CCCF.C", 3, "three-sided city"),
    ("CCCF.C+s", 1, "three-sided city, shield"),
    ("CCCR.C", 1, "three-sided city with road"),
    ("CCCR.C+s", 2, "three-sided city with road, shield"),
    ("CCCC.C+s", 1, "full city, shield"),
    ("CCRR.RC", 3, "city corner with road curve"),
    ("CCRR.RC+s", 2, "city corner with road curve, shield"),
    ("CRFR.R", 3, "city cap with straight road"),
    ("CRRF.R", 3, "city cap with road curve"),
    ("CFRR.R", 3, "city cap with road curve (mirrored)"),
    ("CRRR.V", 3, "city cap with crossing"),
]


def rotl(x, k):
    return ((x << k) | (x >> (64 - k))) & MASK


class Rng:
    """xoshiro256++, its four words of state filled by SplitMix64 from the seed."""

    def __init__(self, seed):
        z = seed & MASK
        s = []
        for _ in range(4):
            z = (z + 0x9E3779B97F4A7C15) & MASK
            x = z
            x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK
            x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK
            s.append(x ^ (x >> 31))
        self.s = s

    def next_u64(self):
        s = self.s
        result = (rotl((s[0] + s[3]) & MASK, 23) + s[0]) & MASK
        t = (s[1] << 17) & MASK
        s[2] ^= s[0]
        s[3] ^= s[1]
        s[1] ^= s[2]
        s[0] ^= s[3]
        s[2] ^= t
        s[3] = rotl(s[3], 45)
        return result

    def below(self, n):
        """Uniform over 0..n-1. Values in the top partial block are thrown away and drawn
        again, so no number is more likely than another."""
        zone = MASK - (MASK % n)
        while True:
            r = self.next_u64()
            if r < zone:
                return r % n


def bag_order(seed):
    """The tile numbers in the order they leave the bag."""
    counts = [count for _, count, _ in TILES]
    rng = Rng(seed)
    order = []
    while sum(counts):
        k = rng.below(sum(counts))
        for tile, count in enumerate(counts):
            if k < count:
                counts[tile] -= 1
                order.append(tile)
                break
            k -= count
    return order


def check(order, record):
    """Problems found comparing a bag order with an API game record; empty when it matches.

    A move's `tile` is the next tile out of the bag, and its `setAside` the tiles drawn
    after it that fit nowhere, which come out of the bag before the next move's tile. The
    record lists those by tile number, not in draw order, so they are compared as a group.
    """
    problems = []
    at = 0
    for move in record["moves"]:
        ply = move["ply"]
        if at >= len(order) or order[at] != move["tile"]:
            expected = "nothing" if at >= len(order) else order[at]
            problems.append(f"ply {ply}: played tile {move['tile']}, the bag gives {expected}")
            return problems
        at += 1
        aside = sorted(move.get("setAside") or [])
        drawn = sorted(order[at : at + len(aside)])
        if aside != drawn:
            problems.append(f"after ply {ply}: set aside {aside}, the bag gives {drawn}")
            return problems
        at += len(aside)
    return problems


def main(argv):
    if len(argv) not in (2, 4) or (len(argv) == 4 and argv[2] != "--check"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    seed = int(argv[1])
    order = bag_order(seed)
    if len(argv) == 4:
        with open(argv[3], encoding="utf-8") as f:
            record = json.load(f)
        problems = check(order, record)
        for p in problems:
            print(p)
        if problems:
            return 1
        n = sum(1 + len(m.get("setAside") or []) for m in record["moves"])
        print(f"all {n} tiles drawn in {record.get('id', 'the game')} match seed {seed}")
        return 0
    print(f"# seed {seed}")
    print("# draw = ply until a tile is set aside: each one moves every later tile a ply on")
    print("# seat 0 plays even plies, seat 1 odd ones")
    for draw, tile in enumerate(order):
        name, _, what = TILES[tile]
        print(f"{draw:2}  seat {draw % 2}  {tile:2}  {name:<9}  {what}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

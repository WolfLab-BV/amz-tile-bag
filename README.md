# AlphaMeeple Zero tile bag

How [AlphaMeeple Zero](https://alphameeplezero.com) draws tiles, and a checker that replays any finished game's bag from its seed. Plain Python 3, no dependencies.

Every game starts from a random 63-bit seed, drawn by the server from a cryptographic random source; only a game started from a finished game's seed, to replay its bag, takes that seed instead. The seed decides the whole order of the bag before the first move, and nothing a player does changes it. Once a game is over, its seed is public, so you can replay the bag and compare it with the tiles that were played.

## Check a game

1. Get the game's seed: paste the game's link into "How tiles are drawn" on [alphameeplezero.com/developers?view=fairplay](https://alphameeplezero.com/developers?view=fairplay), or read `seed` from the game record of the API (`GET /api/v1/games/{id}`). Only a game that is over (finished, resigned, lost on time or abandoned) has one: the seed of a game in play would give away every tile still to come.
2. Print the bag:

   ```
   python3 bag.py 799194603089823369
   ```

   ```
    0  seat 0   2  RFRF.R     straight road
    1  seat 1   6  CFFF.F     city cap
    2  seat 0  10  CCFF.F     two adjacent city caps
   …
   ```

   Each line is a draw: its number, the seat that plays it, the tile's number (the `tile` of a move in the API) and the tile.
3. Compare it with the game's moves. With an API game record saved as `game.json`, the checker does it for you:

   ```
   python3 bag.py 799194603089823369 --check game.json
   ```

## Tile names

A tile's name, such as `CCRR.RC+s`, describes it as it lies unturned:

- **Four letters, the edges** in the order north, east, south, west: `C` city, `R` road, `F` field. `CCRR` has city on the north and east edges and road on the south and west.
- **After the dot, the middle** of the tile: `M` a monastery, `R` a road running through, `V` roads that end in a crossing, `C` a city joining its edges, `F` a field, so cities on the edges stay apart, and `RC` both a road and a city.
- **`+s`**, a shield on the city.

So `CCRR.RC+s` is a city corner with a shield and a road curving past it, and `CFCF.F` two city caps on opposite edges with field between them. The API's `GET /api/v1/tiles` lists the same names and numbers.

## How a draw works

- **The bag** holds the 71 tiles of the base game left after the start tile, a city cap with a straight road, is put on the board. `TILES` in `bag.py` lists them in the engine's order.
- **The generator** is [xoshiro256++](https://prng.di.unimi.it/), with its four words of state filled from the seed by SplitMix64.
- **A draw** takes a number `k` uniformly below the count of tiles left, then walks `TILES` in order, subtracting each tile's copies left, until `k` falls inside one. That copy leaves the bag. "Uniformly" is exact: an output in the top partial block of the 64-bit range is thrown away and drawn again, so no tile is favoured by rounding.
- **A tile that fits nowhere** on the board is set aside, out of the game, and the next tile is drawn at once for the same player. It still comes out of the bag in its turn, so the order never changes, but every later tile moves one ply on and the seats swap from there. The checker does not know the board, so its `seat` column holds until the first tile set aside; the `--check` option reads the set-aside tiles from the game record and follows them.

The seats take turns, seat 0 first: without set-aside tiles, seat 0 plays draws 0, 2, 4 and so on.

## Tests

```
python3 -m unittest test_bag.py
```

`vectors.txt` holds known answers: the generator's first outputs and the whole bag for a few seeds. The engine's own test suite checks the engine against the same file and against the tile table in `bag.py`, so the site cannot change how it draws without this checker failing first.

## License

MIT, see `LICENSE`.

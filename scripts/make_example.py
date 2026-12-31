"""Counts for the demo: a 5% sample of the Adult table, with one set of counts for every blur the search tries.
No row and no value of the table is kept, only how many patterns are how rare and appear how often."""
import json, pathlib, random, sys
from collections import Counter
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent / "src"), str(pathlib.Path(__file__).resolve().parent)]
from tables import adult  # noqa: E402
from oneofakind.blur import Table, search, ways  # noqa: E402

names, rows = adult()
keep = [names.index(c) for c in ("age", "education", "marital", "occupation", "race", "sex", "hours")]
names = [names[i] for i in keep]; rows = [tuple(r[i] for i in keep) for r in rows]
pick = random.Random(90).sample(range(len(rows)), round(len(rows) * .05)); t = Table(names, [rows[i] for i in pick]); seen = {}

class Watch:
    ways, bits = t.ways, t.bits
    def cells(self, state):
        c = t.cells(state); seen[",".join(map(str, state))] = [[b, k, v] for (b, k), v in sorted(c.items())]; return c

path = search(Watch(), len(rows), .05); how = [dict(ways([rows[i][j] for i in pick])) for j in range(len(names))]; true = []
for state, _ in path:
    full = list(zip(*([how[j][t.ways[j][s]](r[j]) for r in rows] for j, s in enumerate(state)))); c = Counter(full); true.append(sum(c[full[i]] == 1 for i in pick))
out = pathlib.Path(__file__).resolve().parent.parent / "src/oneofakind/example"; out.mkdir(exist_ok=True)
(out / "counts.json").write_text(json.dumps({"everyone": len(rows), "rows": len(pick), "names": ["marital status" if n == "marital" else "weekly hours" if n == "hours" else n for n in names], "ways": t.ways, "bits": [[round(b, 6) for b in x] for x in t.bits], "cells": seen,
    "truth": {",".join(map(str, s)): v for (s, _), v in zip(path, true)}}, separators=(",", ":")) + "\n")
print(len(seen), "sets of counts")
for (s, r), v in zip(path, true): print([t.names[j] + ": " + t.ways[j][x] for j, x in enumerate(s) if x], {k: round(v) for k, v in r.items()}, "true", v)

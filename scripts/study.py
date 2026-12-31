"""study.py dev TABLE: adult, bank or credit. study.py test TABLE: the frozen tool on diabetes or kdd, once."""
import json, math, pathlib, random, sys
from collections import Counter
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent / "src"), str(pathlib.Path(__file__).resolve().parent)]
import tables  # noqa: E402
from oneofakind.blur import Table, search, ways  # noqa: E402
from oneofakind.estimate import MISS, cells_of, one_of_a_kind  # noqa: E402

def independent(S, everyone):
    """The simple rival: treat the columns as unrelated, and ask how many other rows should share the pattern."""
    n = len(S); m = [Counter(r[j] for r in S) for j in range(len(S[0]))]; c = Counter(S)
    return sum(math.exp(-(everyone - n) * math.prod(m[j][x] / n for j, x in enumerate(r))) for r, v in c.items() if v == 1)

def misses(names, rows, trials, seed):
    rng = random.Random(seed); N = len(rows); out = {}
    for share in MISS:
        got = []
        for _ in range(trials):
            cols = sorted(rng.sample(range(len(names)), rng.randint(3, len(names)))); T = [tuple(r[j] for j in cols) for r in rows]; full = Counter(T)
            S = rng.sample(T, round(N * share)); n = len(S); r = one_of_a_kind(cells_of(list(zip(*S))), N)
            true = sum(full[x] == 1 for x, v in Counter(S).items() if v == 1)
            got.append((true / n, r["alone"] / n, r["unique"] / n, independent(S, N) / n))
        e = [sorted(abs(g[i] - g[0]) for g in got) for i in (1, 2, 3)]
        out[share] = {"rows": round(N * share), "trials": trials, "truly unique": round(sum(g[0] for g in got) / trials, 4), "average miss": {k: round(sum(x) / trials, 4) for k, x in zip(("sample only", "oneofakind", "unrelated columns"), e)},
                      "bias": round(sum(g[2] - g[0] for g in got) / trials, 4), "nine in ten within": round(e[1][math.ceil(.9 * trials) - 1], 4), "worst": round(e[1][-1], 4), "inside promised miss": round(sum(x <= MISS[share] for x in e[1]) / trials, 3)}
        print(share, out[share], flush=True)
    return out

def blurs(names, rows, seed, runs, target=.05):
    """Blur a sample to the target, blur everyone in the same way, and count."""
    rng = random.Random(seed); N = len(rows); out = []
    for i in range(runs):
        cols = sorted(rng.sample(range(len(names)), rng.randint(5, min(8, len(names))))); T = [tuple(r[j] for j in cols) for r in rows]
        share = (.02, .05, .1)[i % 3]; pick = rng.sample(range(N), round(N * share)); S = [T[k] for k in pick]; t = Table([names[j] for j in cols], S)
        path = search(t, N, target); how = [dict(ways(c)) for c in zip(*S)]
        def true(state):
            full = list(zip(*([how[j][t.ways[j][s]](r[j]) for r in T] for j, s in enumerate(state)))); c = Counter(full); return round(sum(c[full[k]] == 1 for k in pick) / len(pick), 4)
        end = path[-1][0]
        out.append({"share": share, "columns": len(cols), "true before": true(path[0][0]), "estimated after": round(path[-1][1]["unique"] / len(pick), 4), "true after": true(end), "left out": sum(t.ways[j][s] == "left out" for j, s in enumerate(end))}); print(out[-1], flush=True)
    print("met the target", sum(o["true after"] <= target for o in out), "of", runs)
    return out

if __name__ == "__main__":
    kind, name = sys.argv[1:]
    names, rows = getattr(tables, name)(); print(name, len(rows), names)
    out = {"rows": len(rows), "columns": names, "misses": misses(names, rows, 40, 5), "blurs": blurs(names, rows, 6, 12)}
    (pathlib.Path(__file__).resolve().parent.parent / f"study/{kind}-{name}.json").write_text(json.dumps(out, indent=1) + "\n")

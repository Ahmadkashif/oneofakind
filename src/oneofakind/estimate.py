"""How many rows that look unique in a sample are unique in everyone?

Everything here works from counts, never from rows. A pattern is one mix of values, such as (39, nurse, F).
cells[bin, k] says how many patterns of about that rarity appear on exactly k rows of the sample. The rarity of a
pattern is how often it would turn up if the columns had nothing to do with each other, on a log scale in steps of WIDTH.
"""
import math
from collections import Counter

WIDTH = 0.5

# Nine in ten estimates missed by less than this share of rows, on three tables with random column sets.
# Filled in from scripts/study.py dev. The key is the sample's share of everyone.
MISS = {0.01: 0.22, 0.02: 0.16, 0.05: 0.08, 0.1: 0.065, 0.25: 0.03}


def cells_of(columns):
    """Cells for a table given as a list of columns."""
    n = len(columns[0])
    rare = []
    for column in columns:
        rare.append({v: math.log(c / n) for v, c in Counter(column).items()})
    out = Counter()
    for pattern, k in Counter(zip(*columns)).items():
        out[round(math.fsum(r[v] for r, v in zip(rare, pattern)) / WIDTH), k] += 1
    return dict(out)


def rows_in(cells):
    return sum(k * c for (_, k), c in cells.items())


def one_of_a_kind(cells, everyone):
    """Rows, rows unique in the sample, and rows estimated to be unique in everyone."""
    n = rows_in(cells)
    alone = sum(c for (_, k), c in cells.items() if k == 1)
    if everyone <= n or not alone:
        return {"rows": n, "alone": alone, "unique": float(alone)}
    shape, scale = fit(cells)
    more = everyone / n - 1
    unique = 0.0
    for (b, k), c in cells.items():
        if k == 1:
            s = scale(b)
            # the chance that none of the unseen rows repeats a pattern seen once
            unique += c * ((1 + s) / (1 + s + s * more)) ** (shape + 1)
    return {"rows": n, "alone": alone, "unique": unique}


def usual_miss(n, everyone):
    """The miss to expect for this sample size, or None if the sample is a smaller share than any we tested."""
    if everyone <= n:
        return 0.0
    tested = [s for s in MISS if s <= n / everyone * 1.001]
    return MISS[max(tested)] if tested else None


def fit(cells):
    """Fit how often patterns repeat: a negative binomial with no zeros, whose size depends on rarity.

    Returns its shape and a function from bin to scale.
    """
    kinds = sum(cells.values())
    mean = sum(b * c for (b, _), c in cells.items()) / kinds
    spread = math.sqrt(sum((b - mean) ** 2 * c for (b, _), c in cells.items()) / kinds) + 1e-6
    by_k, by_bin = Counter(), {}
    for (b, k), c in cells.items():
        by_k[k] += c
        patterns, rows = by_bin.get(b, (0, 0))
        by_bin[b] = patterns + c, rows + k * c
    by_k, bins = sorted(by_k.items()), [((b - mean) / spread, p, r) for b, (p, r) in sorted(by_bin.items())]

    def cost(p):
        if p[0] > 4:
            return 1e15 + p[0]
        a = math.exp(p[0]) - 1
        first = math.lgamma(1 + a)
        good = sum(c * (math.lgamma(k + a) - first - math.lgamma(k + 1)) for k, c in by_k)
        for x, patterns, rows in bins:
            log_s = max(-30.0, min(30.0, p[1] + p[2] * x))
            log_p = -math.log1p(math.exp(log_s))
            seen = -log_p if abs(a) < 1e-6 else math.expm1(-a * log_p) / a
            good += rows * (log_s + log_p) - patterns * math.log(max(seen, 1e-300))
        return 1e-3 * sum(v * v for v in p) - good

    p, _ = min((downhill(cost, start) for start in ((-0.5, 0.0, 0.5), (0.5, -2.0, 1.0))), key=lambda r: r[1])
    return math.exp(p[0]) - 1, lambda b: math.exp(max(-30.0, min(30.0, p[1] + p[2] * (b - mean) / spread)))


def downhill(f, start, step=0.7, rounds=160):
    """Nelder and Mead's search for a low point."""
    d = len(start)
    points = [list(start)] + [[v + (step if i == j else 0) for j, v in enumerate(start)] for i in range(d)]
    pairs = [(f(p), p) for p in points]
    for _ in range(rounds):
        pairs.sort(key=lambda t: t[0])
        if pairs[-1][0] - pairs[0][0] < 1e-4:
            break
        worst, top = pairs[-1]
        mid = [sum(p[j] for _, p in pairs[:-1]) / d for j in range(d)]

        def at(t):
            p = [m + t * (w - m) for m, w in zip(mid, top)]
            return f(p), p

        r = at(-1)
        if r[0] < pairs[0][0]:
            pairs[-1] = min(at(-2), r, key=lambda t: t[0])
        elif r[0] < pairs[-2][0]:
            pairs[-1] = r
        else:
            h = at(0.5) if r[0] >= worst else at(-0.5)
            if h[0] < min(r[0], worst):
                pairs[-1] = h
            else:
                best = pairs[0][1]
                pairs = [pairs[0]] + [(f(q), q) for q in ([(a + b) / 2 for a, b in zip(best, p)] for _, p in pairs[1:])]
    best = min(pairs, key=lambda t: t[0])
    return best[1], best[0]


def cautious(cells, everyone):
    """Like one_of_a_kind, but takes the higher of two estimates. The search for blurs uses this one, because a
    search tends to pick just those blurs that a single model rates too kindly."""
    got = one_of_a_kind(cells, everyone)
    if everyone > got["rows"] and got["alone"]:
        got["unique"] = max(got["unique"], got["alone"] * pitman(cells, everyone))
    return got


def pitman(cells, everyone):
    """Chance that a pattern seen once stays alone, under the Pitman model. It looks only at how often patterns
    repeat and knows nothing about rarity."""
    counts = Counter()
    for (_, k), c in cells.items():
        counts[k] += c
    counts, n, kinds = sorted(counts.items()), rows_in(cells), sum(counts.values())

    def cost(p):
        if not -20 < p[0] < 20 or not -12 < p[1] < 40:
            return 1e15 + abs(p[0]) + abs(p[1])
        alpha, theta = 1 / (1 + math.exp(-p[0])), math.exp(p[1])
        good = (kinds - 1) * math.log(alpha) + math.lgamma(kinds + theta / alpha) - math.lgamma(1 + theta / alpha)
        good += math.lgamma(theta + 1) - math.lgamma(theta + n)
        one = math.lgamma(1 - alpha) if alpha < 1 else math.inf
        return -good - sum(c * (math.lgamma(k - alpha) - one) for k, c in counts if k > 1) + 1e-3 * (p[0] ** 2 + p[1] ** 2)

    p, _ = min((downhill(cost, start) for start in ((0.0, 5.0), (-3.0, 8.0))), key=lambda r: r[1])
    alpha, theta = 1 / (1 + math.exp(-p[0])), math.exp(p[1])
    a, b = n + theta, everyone + theta
    return math.exp(math.lgamma(b - 1 + alpha) - math.lgamma(a - 1 + alpha) + math.lgamma(a) - math.lgamma(b))

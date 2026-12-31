"""Ways to blur each column, and a search for the blurs that cost least."""
import math
from collections import Counter

from .estimate import cautious, cells_of


def number(text):
    try:
        v = float(text)
        return v if math.isfinite(v) else None
    except ValueError:
        return None


def nice(x):
    """The nearest of 1, 2, 5, 10, 20, 50 and so on."""
    p = 10.0 ** math.floor(math.log10(x))
    return min((m * p for m in (1, 2, 5, 10)), key=lambda v: abs(math.log(v / x)))


def show(x):
    return f"{x:.10g}"


def ways(values):
    """Blurs for one column, mildest first: [(what it does in words, function on a value)]."""
    seen = Counter(values)
    n = len(values)
    out = [("as it is", lambda v: v)]
    nums = {v: number(v) for v in seen}
    known = [x for x in nums.values() if x is not None]
    if len(seen) > 10 and sum(c for v, c in seen.items() if nums[v] is not None) >= 0.9 * n:
        spread = sorted(x for v, x in nums.items() if x is not None for _ in range(seen[v]))
        width = spread[int(len(spread) * 0.95)] - spread[int(len(spread) * 0.05)]
        whole = all(x == int(x) for x in known)
        steps = sorted({nice(width / parts) for parts in (16, 8, 4)}) if width > 0 else []
        for w in steps:
            if whole and w < 2:
                continue

            def band(v, w=w):
                x = nums.get(v, number(v))
                if x is None:
                    return v
                low = math.floor(x / w) * w
                return f"{show(low)} to {show(low + w - 1) if whole else 'under ' + show(low + w)}"
            out.append((f"in bands of {show(w)}", band))
    else:
        for least in (0.01, 0.05, 0.2):
            rare = {v for v, c in seen.items() if c < least * n}
            if len(rare) > 1:
                out.append((f"values under {least:.0%} of rows joined as 'other'", lambda v, rare=rare: "other" if v in rare else v))
    if len(seen) > 1:
        out.append(("left out", lambda v: ""))
    return out


def detail(column):
    """How much a column tells, in bits (its entropy)."""
    n = len(column)
    return -sum(c / n * math.log2(c / n) for c in Counter(column).values())


class Table:
    """Keeps every blurred form of every column, and counts rows for any mix of them."""

    def __init__(self, names, rows):
        self.names, self.n = list(names), len(rows)
        self.ways, self.columns, self.bits = [], [], []
        for column in zip(*rows):
            forms, words, bits = [], [], []
            for text, f in ways(column):
                got = [f(v) for v in column]
                if bits and detail(got) > bits[-1] - 1e-9 and text != "left out":
                    continue
                forms.append(got), words.append(text), bits.append(detail(got))
            self.columns.append(forms), self.ways.append(words), self.bits.append(bits)

    def blurred(self, state):
        return [forms[s] for forms, s in zip(self.columns, state)]

    def cells(self, state):
        return cells_of(self.blurred(state))


# A search picks the blurs it rates best, and some of those are rated too kindly. So it aims lower than asked.
# With 0.6, 29 of 30 runs on the development tables really ended at or under the target.
SAFETY = 0.6


def search(table, everyone, target):
    """Blur one step at a time, always the step that hides most rows for each bit of detail lost, until the
    estimate is at most SAFETY times `target` (a share of rows). Returns [(state, result)] from the first state to the last."""
    goal = target * SAFETY
    state = tuple(0 for _ in table.ways)
    path = [(state, cautious(table.cells(state), everyone))]
    while path[-1][1]["unique"] > goal * path[-1][1]["rows"]:
        here = path[-1][1]["unique"]
        options = []
        for j, words in enumerate(table.ways):
            for s in range(state[j] + 1, len(words)):
                new = state[:j] + (s,) + state[j + 1:]
                got = cautious(table.cells(new), everyone)
                lost = max(1e-6, table.bits[j][state[j]] - table.bits[j][s])
                options.append(((here - got["unique"]) / lost, new, got))
        if not options:
            break
        _, state, got = max(options, key=lambda o: (o[0], o[1]))
        path.append((state, got))
    # some early steps may no longer be needed
    changed = True
    while changed and len(path) > 1 and path[-1][1]["unique"] <= goal * path[-1][1]["rows"]:
        changed = False
        for j in sorted(range(len(state)), key=lambda j: table.bits[j][state[j]] - table.bits[j][0]):
            if state[j]:
                new = state[:j] + (state[j] - 1,) + state[j + 1:]
                got = cautious(table.cells(new), everyone)
                if got["unique"] <= goal * got["rows"]:
                    state, changed = new, True
                    path.append((state, got))
                    break
    return path

"""Command line: check, blur, demo."""
import argparse
import csv
import json
import sys
from pathlib import Path

from . import page
from .blur import Table, search
from .estimate import one_of_a_kind, usual_miss

EXAMPLE = Path(__file__).parent / "example" / "counts.json"


class BadInput(Exception):
    pass


def read(path, wanted, everyone):
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            text = f.read()
        delimiter = max(",;\t", key=text.split("\n", 1)[0].count)
        rows = [r for r in csv.reader(text.splitlines(keepends=True), delimiter=delimiter) if r]
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        raise BadInput(f"cannot read {path}: {e}") from None
    if len(rows) < 101:
        raise BadInput(f"{path} has {max(0, len(rows) - 1)} rows. It takes at least 100 to say anything")
    names, rows = rows[0], rows[1:]
    odd = next((i for i, r in enumerate(rows, 2) if len(r) != len(names)), None)
    if odd:
        raise BadInput(f"row {odd} of {path} has a different number of columns than the header")
    if wanted:
        missing = [w for w in wanted if w not in names]
        if missing:
            raise BadInput(f"{path} has no column called {' or '.join(missing)}")
        keep = [names.index(w) for w in wanted]
        names, rows = list(wanted), [[r[i] for i in keep] for r in rows]
    if everyone < len(rows):
        raise BadInput(f"--everyone is {everyone}, but the table already has {len(rows)} rows")
    return names, [tuple(v.strip() for v in r) for r in rows]


def warn(names, rows, everyone):
    for name, column in zip(names, zip(*rows)):
        if len(set(column)) > 0.95 * len(rows):
            print(f"warning: {name} is different on almost every row. If it is a number or name given to a person, leave it out.", file=sys.stderr)
    if usual_miss(len(rows), everyone) is None:
        print("warning: the sample is under 1% of everyone. We have not tested samples that small, so take this as a rough guess.", file=sys.stderr)


def tell(got, everyone):
    n = got["rows"]
    print(f"{n:,} rows, taken from {everyone:,}")
    print(f"one of a kind in this table      {got['alone'] / n:6.1%} of rows")
    print(f"one of a kind among everyone     {got['unique'] / n:6.1%} of rows, by our estimate")
    miss = usual_miss(n, everyone)
    if miss:
        print(f"In tests, nine in ten estimates at this sample size were within {miss * 100:.0f} points.")


def describe(table, state):
    return [f"{table.names[j]}: {table.ways[j][s]}" for j, s in enumerate(state) if s]


def cmd_check(a):
    names, rows = read(a.table, a.columns, a.everyone)
    warn(names, rows, a.everyone)
    table = Table(names, rows)
    start = [0] * len(names)
    got = one_of_a_kind(table.cells(start), a.everyone)
    tell(got, a.everyone)
    if len(names) > 1:
        print("\nIf you left out one column:")
        less = []
        for j, name in enumerate(names):
            if len(table.ways[j]) > 1:
                r = one_of_a_kind(table.cells(start[:j] + [len(table.ways[j]) - 1] + start[j + 1:]), a.everyone)
                less.append((r["unique"], name))
        for u, name in sorted(less):
            print(f"  {name:<24}{u / got['rows']:6.1%}")
    return 0


def cmd_blur(a):
    names, rows = read(a.table, a.columns, a.everyone)
    warn(names, rows, a.everyone)
    table = Table(names, rows)
    path = search(table, a.everyone, a.target)
    state, got = path[-1]
    print(f"one of a kind among everyone: {path[0][1]['unique'] / got['rows']:.1%} of rows before, {got['unique'] / got['rows']:.1%} after")
    for line in describe(table, state) or ["nothing needs blurring"]:
        print(f"  {line}")
    if a.out:
        kept = [j for j, s in enumerate(state) if table.ways[j][s] != "left out"]
        columns = table.blurred(state)
        with open(a.out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow([names[j] for j in kept])
            w.writerows(zip(*(columns[j] for j in kept)))
        print(f"Wrote {a.out} with {len(kept)} columns. Columns you did not name are not in it.", file=sys.stderr)
    return 0


class Counted:
    """A table of which only the counts were kept."""

    def __init__(self, d):
        self.names, self.ways, self.bits, self.known = d["names"], d["ways"], d["bits"], d["cells"]

    def cells(self, state):
        return {(b, k): c for b, k, c in self.known[",".join(map(str, state))]}


def cmd_demo(a):
    d = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    table, everyone, n = Counted(d), d["everyone"], d["rows"]
    path = search(table, everyone, 0.05)
    steps = []
    for state, got in path:
        plain = one_of_a_kind(table.cells(state), everyone)
        steps.append({"columns": [(name, words[s]) for name, words, s in zip(table.names, table.ways, state)], "alone": plain["alone"] / n, "estimate": got["unique"] / n if state != path[0][0] else plain["unique"] / n,
                      "truth": d["truth"][",".join(map(str, state))] / n})
    print("A 5% sample of an old US census table without names. Seven columns.")
    tell(one_of_a_kind(table.cells(path[0][0]), everyone), everyone)
    print(f"really one of a kind             {steps[0]['truth']:6.1%} of rows, counted in the full table\n")
    print(f"After {len(steps) - 1} blurs: {steps[-1]['estimate']:.1%} by our estimate, really {steps[-1]['truth']:.1%}")
    for line in describe(table, path[-1][0]):
        print(f"  {line}")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.build(steps, d["names"], n, everyone), encoding="utf-8")
    print(f"Wrote {out}")
    return 0


def share(text):
    v = float(text.rstrip("%")) / 100
    if not 0 < v < 1:
        raise argparse.ArgumentTypeError("must be a percentage between 0 and 100")
    return v


def main(argv=None):
    p = argparse.ArgumentParser(prog="oneofakind", description="Estimates how many people a nameless table would still give away.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, text, run in (("check", "estimate how many rows are one of a kind among everyone", cmd_check), ("blur", "find blurs that bring the number down", cmd_blur)):
        s = sub.add_parser(name, help=text)
        s.add_argument("table", help="a CSV file with a header and one row for each person")
        s.add_argument("--everyone", type=int, required=True, help="how many people the table was drawn from")
        s.add_argument("--columns", type=lambda t: [c.strip() for c in t.split(",")], help="only these columns, those an outsider could know")
        s.set_defaults(run=run)
        if name == "blur":
            s.add_argument("--target", type=share, default=0.05, help="at most this many percent of rows one of a kind (5)")
            s.add_argument("--out", help="write the blurred table here")
    d = sub.add_parser("demo", help="run on counts from a public table and write a page")
    d.add_argument("--out", default="demo/index.html")
    d.set_defaults(run=cmd_demo)
    a = p.parse_args(argv)
    try:
        return a.run(a)
    except (BadInput, OSError) as e:
        print(f"oneofakind: {e}", file=sys.stderr)
        return 2

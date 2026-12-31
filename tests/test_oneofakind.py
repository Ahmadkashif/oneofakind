import csv
import json
import random
import re
from collections import Counter

import pytest

from oneofakind import cli
from oneofakind.blur import Table, nice, search, ways
from oneofakind.estimate import cautious, cells_of, one_of_a_kind, pitman, usual_miss


def people(n, seed=1):
    """Made-up people: a skewed job, an age, a town that depends on the job."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        job = min(int(rng.expovariate(0.25)), 30)
        out.append((str(rng.randint(18, 80)), f"job{job}", f"town{(job * 7 + min(int(rng.expovariate(0.3)), 25)) % 40}"))
    return out


def test_cells_count_patterns_by_rows():
    cells = cells_of([["a", "a", "b", "c"], ["x", "x", "y", "y"]])
    by_k = Counter()
    for (_, k), c in cells.items():
        by_k[k] += c
    assert by_k == {2: 1, 1: 2}


def test_the_whole_population_needs_no_estimate():
    cells = cells_of(list(zip(*people(500))))
    got = one_of_a_kind(cells, 500)
    assert got["unique"] == got["alone"] and usual_miss(500, 500) == 0


@pytest.mark.parametrize("n", [1500, 3000, 7500])
def test_estimate_is_close_and_beats_the_sample_count(n):
    everyone = people(30000)
    full = Counter(everyone)
    sample = random.Random(n).sample(everyone, n)
    true = sum(full[r] == 1 for r in sample) / n
    got = one_of_a_kind(cells_of(list(zip(*sample))), 30000)
    miss = abs(got["unique"] / n - true)
    assert miss < usual_miss(n, 30000)
    assert miss < abs(got["alone"] / n - true) / 3


def test_nobody_is_unique_when_everyone_has_many_doubles():
    rng = random.Random(1)
    sample = [(rng.choice("ab"), rng.choice("xyz")) for _ in range(400)] + [("a", "rare")]
    assert one_of_a_kind(cells_of(list(zip(*sample))), 1_000_000)["unique"] < 0.6


def test_a_column_of_ids_leaves_everyone_exposed():
    sample = [(str(i), "x") for i in range(1000)]
    assert one_of_a_kind(cells_of(list(zip(*sample))), 10000)["unique"] > 950


def test_more_people_can_only_lower_the_estimate():
    cells = cells_of(list(zip(*people(2000))))
    got = [one_of_a_kind(cells, n)["unique"] for n in (2000, 5000, 20000, 10**6, 10**9)]
    assert got == sorted(got, reverse=True) and got[-1] >= 0
    assert 0 <= pitman(cells, 10**9) <= pitman(cells, 5000) <= 1
    assert cautious(cells, 20000)["unique"] >= one_of_a_kind(cells, 20000)["unique"]


def test_samples_smaller_than_tested_get_no_promise():
    assert usual_miss(50, 10000) is None and usual_miss(100, 10000) is not None


def test_blurs_for_numbers_and_words():
    ages = [str(18 + i % 60) for i in range(600)] + ["?"]
    forms = dict(ways(ages))
    label = next(k for k in forms if k.startswith("in bands of 5"))
    assert forms[label]("37") == "35 to 39" and forms[label]("?") == "?"
    jobs = ["nurse"] * 500 + ["cook"] * 300 + ["astronaut", "clown"]
    other = next(f for k, f in ways(jobs) if "1%" in k)
    assert other("clown") == "other" and other("cook") == "cook"
    assert nice(3.6) == 5 and nice(0.12) == pytest.approx(0.1)
    prices = [str(i / 100) for i in range(1000)]
    assert dict(ways(prices))["in bands of 1"]("3.7") == "3 to under 4"


def test_search_meets_the_target_in_the_full_population():
    everyone = people(20000, seed=3)
    pick = random.Random(5).sample(range(20000), 2000)
    sample = [everyone[i] for i in pick]
    table = Table(["age", "job", "town"], sample)
    state, got = search(table, 20000, 0.05)[-1]
    how = [dict(ways(c))[table.ways[j][s]] for j, (c, s) in enumerate(zip(zip(*sample), state))]
    full = Counter(tuple(f(v) for f, v in zip(how, r)) for r in everyone)
    true = sum(full[tuple(f(v) for f, v in zip(how, everyone[i]))] == 1 for i in pick) / 2000
    assert true <= 0.05 and got["unique"] <= 0.05 * 2000
    assert any(table.ways[j][s] != "left out" for j, s in enumerate(state))


def save(path, names, rows):
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows([names, *rows])
    return str(path)


def test_check_and_blur_commands_never_show_a_value(tmp_path, capsys):
    rows = people(1500)
    f = save(tmp_path / "p.csv", ["age", "job", "town"], rows)
    out = tmp_path / "o.csv"
    assert cli.main(["check", f, "--everyone", "30000"]) == 0
    assert cli.main(["blur", f, "--everyone", "30000", "--target", "3%", "--columns", "age,job", "--out", str(out)]) == 0
    said = "".join(capsys.readouterr())
    assert "by our estimate" in said and not re.search(r"job\d|town\d", said)
    made = list(csv.reader(open(out)))
    assert len(made) == 1501 and "town" not in made[0]


def test_id_columns_and_tiny_samples_are_warned_about(tmp_path, capsys):
    f = save(tmp_path / "p.csv", ["id", "job"], [(i, f"j{i % 5}") for i in range(200)])
    assert cli.main(["check", f, "--everyone", "1000000"]) == 0
    err = capsys.readouterr().err
    assert "id is different on almost every row" in err and "under 1%" in err


def test_bad_input_gives_a_message_and_code_2(tmp_path, capsys):
    f = save(tmp_path / "p.csv", ["a", "b"], [(i % 7, i % 3) for i in range(200)])
    short = save(tmp_path / "s.csv", ["a"], [(1,)])
    torn = save(tmp_path / "t.csv", ["a", "b"], [(1, 2)] * 150 + [(1,)])
    for args in (["none.csv", "--everyone", "9"], [f, "--everyone", "100"], [f, "--everyone", "900", "--columns", "a,zip"], [short, "--everyone", "9"], [torn, "--everyone", "900"]):
        assert cli.main(["check", *args]) == 2
    assert capsys.readouterr().err.count("oneofakind:") == 5


def test_demo_holds_counts_only_and_its_page_is_self_contained(tmp_path, capsys):
    d = json.loads(cli.EXAMPLE.read_text())
    assert all(len(c) == 3 and all(isinstance(v, int) for v in c) for cells in d["cells"].values() for c in cells)
    assert all(re.fullmatch(r"as it is|left out|in bands of \d+|values under \d+% of rows joined as 'other'", w) for ws in d["ways"] for w in ws)
    out = tmp_path / "index.html"
    assert cli.main(["demo", "--out", str(out)]) == 0
    text, html = capsys.readouterr().out, out.read_text()
    assert abs(float(re.search(r"among everyone +([\d.]+)%", text)[1]) - float(re.search(r"really one of a kind +([\d.]+)%", text)[1])) < 8
    assert not re.search(r"<script src|<link|<img|url\(|https?://", html)

# oneofakind

Taking the names out of a table does not hide the people in it, because a mix of age, job and home town can fit just one person. oneofakind takes a sample table, estimates how many of its rows are one of a kind among everyone, and shows which columns to blur to bring that down.

![The demo page: a crowd of one hundred people with 55 lit up, and a slider that blurs the columns](demo/screenshot.png)

It is a check, not a proof. A low number does not make a table anonymous, and this is not legal advice.

## Quick start

```sh
uv run oneofakind demo
uv run oneofakind check people.csv --everyone 250000 --columns age,job,town
uv run oneofakind blur people.csv --everyone 250000 --columns age,job,town --target 5 --out blurred.csv
```

`people.csv` has a header and one row for each person. `--everyone` is how many people the sample was drawn from. `--columns` picks the facts an outsider could know. Leave out names, ids and phone numbers first: they single out everybody. The blurred table has only the columns you named.

The tool prints percentages and column names, never a row or a value.

## How it works

1. It counts how many mixes of values appear on one row, two rows and so on.
2. For each mix it also works out how rare it should be, from how rare each value is on its own.
3. It fits a curve for how often mixes repeat, depending on that rarity (a negative binomial model with three numbers). The curve gives the chance that nobody outside the sample shares the mix.
4. To blur, it tries wider bands for numbers, joining rare values as "other", and leaving a column out. Each step hides the most people for the detail it costs. It believes the higher of two estimates and aims at 60% of your target, because a search tends to pick the blurs that a model rates too kindly.

No machine learning model is trained. It needs only Python.

## Results

A full table plays "everyone". The tool sees a random sample, and we count the truth in the full table. Each line is 40 random choices of three or more columns. The numbers are the average miss, in points of 100 rows. Lower is better.

**Two tables that were not used to design it**, scored once:

| Table | Sample | oneofakind | Columns assumed unrelated | Unique in the sample |
|---|---|---|---|---|
| Diabetes, 101,766 rows | 1% | **3.7** | 4.0 | 45.7 |
| | 5% | **1.3** | 4.6 | 29.2 |
| | 25% | **0.6** | 2.3 | 11.0 |
| Census income, 299,285 rows | 1% | **2.0** | 10.8 | 28.5 |
| | 5% | **0.5** | 6.5 | 15.1 |
| | 25% | **0.4** | 3.9 | 6.6 |

Every one of these 400 estimates (five sample sizes) was inside the miss that the tool states.

**Three tables used to design it** (Adult, bank marketing, credit cards; 30,000 to 48,842 rows): 6 to 10 points off with a 1% sample, 2.0 to 3.7 with 5%, and 0.6 to 1.5 with 25%. With a 1% sample of the bank table, assuming the columns are unrelated did slightly better, 9.3 against 9.9.

**Blurring to 5%.** On the fresh tables, all 24 runs really ended at or under 5% in the full table. On the design tables it was 32 of 36. All four that failed had a 2% sample of 600 to 1,000 rows, and the worst ended at 10.5%. Use a bigger sample if you can.

**What went wrong first.** An earlier version used a simpler model (Pitman) fitted on Adult alone. On the bank and credit tables only 52% to 90% of its estimates were inside the stated miss, depending on table and sample size. Those two tables then became design tables, the model was replaced, and the two fresh tables above were fetched for the test. The first scores are in `study/first`.

I also started the fresh test once and stopped it before reading any score, to add the 60% margin to the blur search. The estimate itself did not change.

## Limits

- The sample must be random. A list of your own customers is not a random sample of a country.
- Samples under 1% of everyone are untested, and the tool warns about them. Most samples of a whole country are far smaller than that.
- One of a kind is not the only danger. Two people who share a mix are nearly as exposed, and so is a group whose secret column is the same for all.
- It treats values as exact. An outsider who knows someone's age roughly will do worse, and one who knows more columns will do better.
- Each row counts as one person. In the diabetes table some people have several rows.
- The search is greedy. It finds a good set of blurs, not always the best.

## Data and licence

The repo holds no table. The demo runs on counts from a sample of the Adult table. See [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT.

To repeat the tests, unpack the tables into `data/` as `scripts/tables.py` expects, then run `uv run --with xlrd python scripts/study.py test diabetes`, and the same for `test kdd`, `dev adult`, `dev bank` and `dev credit`.

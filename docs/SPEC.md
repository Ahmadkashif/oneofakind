# Spec

**User:** someone about to share a table about people with the names removed, who holds a sample of the people it could describe.

## Criteria

1. From a sample and the number of people it was drawn from, estimates the share of rows that are one of a kind among everyone.
2. Is closer to the truth than counting unique rows in the sample, and than assuming the columns are unrelated, on tables it was not tuned on.
3. States the miss to expect at each sample size, and says so when the sample is smaller than any tested.
4. Finds blurs that bring the share down to a target, and writes the blurred table.
5. Never prints a row or a value from the table.
6. `demo` works offline from counts only and writes one page with nothing loaded from elsewhere.

## Out of scope

- Proving that a table is anonymous, or meets any law.
- Other ways to learn about people, such as linking two tables or guessing a secret column when all similar people share it.
- Samples that were not drawn at random.

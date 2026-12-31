# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `15 passed in 1.45s`

**Demo:** `uv run oneofakind demo`, offline, about a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Estimate for everyone | `test_estimate_is_close_and_beats_the_sample_count`, `test_more_people_can_only_lower_the_estimate`, `test_the_whole_population_needs_no_estimate` |
| 2. Closer than two simple methods | `study/test-diabetes.json`, `study/test-kdd.json` |
| 3. States the miss | same files, "inside promised miss" is 1.0 throughout. `test_samples_smaller_than_tested_get_no_promise` |
| 4. Blurs to a target | `test_search_meets_the_target_in_the_full_population`, "blurs" in `study/` |
| 5. Shows no rows or values | `test_check_and_blur_commands_never_show_a_value`, `test_demo_holds_counts_only_and_its_page_is_self_contained` |
| 6. Offline page | the same test, page viewed at 1100 and 375 pixels wide |

**Known gaps**

- Untested for samples under 1% of everyone.
- With small samples (2%, under 1,000 rows) the blurs missed the 5% target in 4 of 12 design runs.
- Needs a random sample, which real tables often are not.

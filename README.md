# latency-diff

Compare two request traces by route and flag increases in p95 latency. Runs locally with Python 3.10+ and the standard library.

## Try it

```sh
python3 latency_diff.py examples/before.csv examples/after.csv
```

```text
Route | Before p50/95/99 | After p50/95/99 | Δp95 (ms) | Result
/feed | 44/67/69 | 37/60/62 | -7 | OK
/search | 99/144/148 | 99/179/183 | +35 | SLOWER
```

The synthetic search trace has the same median in both runs. Only the slowest ten requests changed. The command intentionally exits with code 1 because the p95 increase exceeds the default 20 ms budget.

## Use your own traces

Supply two UTF-8 CSVs with one row per request. Use a route template so different IDs count toward the same route.

```csv
route,duration_ms
GET /items/:id,42.5
GET /items/:id,86
```

```sh
python3 latency_diff.py baseline.csv candidate.csv --budget-ms 10 --min-samples 100 --strict --json
```

- **Exit 0** means no eligible route exceeded the budget. New routes are reported separately.
- **Exit 1** means a regression. With `--strict`, missing baseline routes in the candidate or insufficient samples also fail the check.
- **Exit 2** indicates invalid input or a file error.

The minimum defaults to 20 observations per route in each file. JSON includes counts. Percentiles use nearest rank, so p95 is the 95th smallest observation out of 100. This checks an absolute budget, without estimating statistical significance. Compare runs with similar load and use larger samples for stable tail estimates.

Both files are held in memory. For N observations the worst-case sorting cost is O(N log N).

Run the tests with `python3 -m unittest -v`.

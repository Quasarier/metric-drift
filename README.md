# metric-drift

Two dashboards disagree about January revenue. Which orders explain the gap, and which SQL clauses changed their contributions?

This Codex skill compares SQL definitions and uses a Python helper to check the numbers on a read-only SQLite snapshot. The helper runs independently with Python 3.11+ and the standard library.

## Reproduce the example

From the repository root, choose a fresh filename for the sample database.

```sh
python examples/build.py sample.db
python scripts/drift.py sample.db examples/paid.sql examples/mixed.sql --left-rows examples/paid_rows.sql --right-rows examples/mixed_rows.sql
```

The [sample report](examples/report.json) shows **1,800 → 3,050 cents**. Order 001 contributes 800 extra cents because its two tags each carry the discounted amount of 1,000. The right query also includes refunded order 002 for 450 cents.

### Isolate the causes

Run the helper on consecutive pairs of queries below without the row flags. The tests reproduce each step against the same [orders](examples/orders.csv) and [tags](examples/tags.csv).

| Query | Change from previous query | Cents | Delta |
| --- | --- | ---: | ---: |
| [Paid](examples/paid.sql) | January paid orders | 1,800 | — |
| [All statuses](examples/all_statuses.sql) | Include refunds | 2,250 | +450 |
| [All tagged](examples/all_tagged.sql) | Join one row per tag | 3,450 | +1,200 |
| [Mixed](examples/mixed.sql) | Deduct discount per joined row | 3,050 | −400 |

The order matters. Applying the discount before introducing the join would initially subtract 200 cents. The table explains the same 1,250-cent gap as the order breakdown.

Try a second comparison with identical totals. The right side drops order 002 and adds order 004 on February 1. Each is worth 450 cents.

```sh
python scripts/drift.py sample.db examples/all_statuses.sql examples/inclusive.sql --left-rows examples/all_statuses_rows.sql --right-rows examples/inclusive_rows.sql
```

## Install for Codex

Clone into your personal skills folder and start a fresh session.

```sh
git clone https://github.com/Quasarier/metric-drift.git ~/.agents/skills/metric-drift
```

Try “Use $metric-drift to explain the gap between paid.sql and mixed.sql on sample.db. Show the orders involved and verify each suspected SQL change.”

## Input and output

- Pass an existing SQLite file and two UTF-8 SQL files. Each file contains one deterministic SELECT returning a single finite number. Both queries run in one read transaction. Pin date parameters explicitly.
- For an additive breakdown, supply both row files. Each returns a nonblank text key and numeric contribution. Repeated IDs are preserved. The helper rejects sums that disagree with either metric. Matching sums alone cannot validate the choice of key or query semantics.
- JSON numbers for amounts are decimal strings. Delta means right minus left. Changes are ordered by absolute key delta. Increases and decreases sum positive and negative key deltas respectively. A changed distribution within one key can have a zero delta.
- Use integer cents for exact monetary checks. SQLite floating-point rounding can cause reconciliation failures. For averages and rates compare components separately.
- Exit 0 means the comparison ran, including when values differ. Invalid input or failed reconciliation exits 2. Breakdown rows must fit in memory. The SQLite progress handler checks a 30-second budget. Use trusted local files and review reports before sharing identifiers.
- The agent interprets SQL and prepares contribution queries. The CLI executes the supplied queries. Other dialects are limited to written review.

## Tests

Run `python -m unittest discover -s tests -v`. Fixtures cover filters, dates, joins, counts, discounts, missing values, offsetting changes and invalid inputs.

MIT licensed.

---
name: metric-drift
description: Explain why two SQL queries disagree on a KPI such as revenue or order count. Compare filters, joins, grain and NULL handling, and reconcile additive differences by entity on a SQLite snapshot.
---

Identify both queries, metric definition, snapshot, units, time zone and expected grain. Preserve each original query. If intent is unclear, explain both interpretations without choosing a winner.

Compare date boundaries, predicates (especially WHERE after LEFT JOIN), status exclusions, key uniqueness, aggregation before versus after joining, distinctness, NULL defaults, rounding and denominators. Trace changes through CTEs. For unsupported dialects or absent data, give a written comparison and targeted diagnostic SQL, labeling hypotheses as unverified.

For authorized local SQLite data, use Python 3.11+ with absolute paths:
```sh
python "<skill>/scripts/drift.py" "<snapshot>" "<left.sql>" "<right.sql>" --left-rows "<left_rows.sql>" --right-rows "<right_rows.sql>"
```
Each original must return one finite numeric cell. Omit both row options for totals only. Use deterministic SQL and a fixed snapshot across runs. The helper reads local files and returns JSON. Keep temporary SQL outside the source project unless instructed otherwise.

For additive measures, derive a separate two-column SELECT for each side returning a stable nonblank text ID and numeric contribution. Preserve joins, filters and multiplicity. For COUNT(*) emit 1 per row. For COUNT(DISTINCT x) emit one row per non-null distinct x. For SUM preserve sign and handle NULL according to the original aggregate. Use integer minor units for money when available. Inspect derived query semantics even if totals reconcile. Do not sum per-row percentages, averages or medians. Compare numerator and denominator separately for ratios.

Report right minus left and show which keys offset each other even at zero net change. Row counts are clues, not proof of a particular join defect. Test suspected causes by changing one clause at a time on the same snapshot. Show intermediate values and the order of changes because effects may interact. Distinguish observed key deltas from clause effects to avoid counting them twice. Cite SQL files and relevant lines. Include only necessary identifiers, summarize residual uncertainty and propose a regression check. See examples/ only if a worked example is needed.


# Data audit notes (Version 4)

## Accounting identity

On the cleaned IEX round-lot panel (`data/processed/iex_rule605_202608_202609.parquet`):

| OrderType | Covered | Executed (own+away) | Cancelled | Uncoded (clip ≥0) | Neg. residual mass | Identity gap |
|---|---|---|---|---|---|---|
| LNNNN (NMLO) | 5.670e11 | 1.940e9 | 2.199e10 | 5.431e11 | 0 | 0 |
| LYNYN (IOC) | 1.866e11 | 1.471e10 | 1.719e11 | 2.104e7 | 0 | 0 |

Executed uses `CvrdOrderExctdQty + CvrdOrderExctdAwayQty`. Residual is computed as covered − executed − cancelled; non-negative residual mass is then summed. **The identity holding does not independently validate the residual** if residual is defined by subtraction—it only checks that no negative residual mass was discarded inconsistently.

## Venue–month uncoded shares

See `results/tables/venue_sample_summary.csv`. IEX uncoded share ≈ 0.952 (Aug) / 0.964 (Sep). NYSE ≈ 0.0006; Arca ≈ 0.0001. Same raw fields and category codes (`LNNNN`, `LYNYN`, `ROUND`) across venues.

## What remains unverifiable in the monthly file

- Which time-in-force instructions generate IEX’s uncoded remainder (DAY vs GTX/SYS/GTT).
- Whether FAQ 31 recounts inflate multi-day covered totals for the same economic order.
- Investor submission time vs reporting-entity receipt time for effective-spread midpoints.
- Order-level (as opposed to share-fraction) execution probabilities.

## Reproduce

```text
python -m src.v3_polish
python -m src.v4_polish
```

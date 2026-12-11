# Field feasibility audit — speed vs price under revised Rule 605

Audit date: 5 December 2026. Sources: August–September 2026 detailed headers for IEX, NYSE, and Arca; Rule 605 NMS Plan Exhibit A (Release 34-103939 appendix); 17 CFR 242.605; project `docs/data_dictionary.md`.

## Verdict

**Cell-level association is feasible. Individual-execution (or within-cell bucket-conditional) speed–price estimation is not.**

Spreads are one number per reporting cell. Time-to-execution buckets are quantity partitions of the same cell’s executed shares. There is no field that reports effective or realized spread *within* a time bucket. Any regression that treats the cell as if it were an execution would over-claim identification.

The pilot therefore asks only whether **cells** (and matched cross-venue cells) with faster reported execution also report different spreads.

## Header check

All six venue–month detailed files use the same 55 pipe-delimited fields, in Exhibit A order. Field names match across IEX (`IEXG`), NYSE (`XNYS`), and Arca (`ARCX`) for 202608 and 202609.

## Available time-to-execution fields

### Quantity buckets (detailed file)

Exclusive partitions of executed covered shares (Rule 605(a)(1)(i)(G)–(N) / Exhibit A cols 14–21):

| Field | Bucket |
|---|---|
| `CvrdOrderQtyto100microsec` | `< 100 μs` |
| `CvrdOrderQtyto1millisec` | `100 μs` to `< 1 ms` |
| `CvrdOrderQtyto10millisec` | `1 ms` to `< 10 ms` |
| `CvrdOrderQtyto1sec` | `10 ms` to `< 1 s` |
| `CvrdOrderQtyto10sec` | `1 s` to `< 10 s` |
| `CvrdOrderQtyto30sec` | `10 s` to `< 30 s` |
| `CvrdOrderQtyto5min` | `30 s` to `< 5 min` |
| `CvrdOrderQtyOthr` | `≥ 5 min` |

On IEX August round-lot rows with executions, the eight buckets sum to executed shares (own + away) for essentially every cell.

**Clock.** For marketable orders: from **order receipt**. For non-marketable / stop orders: from the time the order **becomes executable**. Waiting time before executability is outside the report. The pilot’s main sample is marketable only so clocks are harmonized.

### Share-weighted average execution time

| Object | Where | Usable for matched stock–month cells? |
|---|---|---|
| `FilledOrderWghtdAvgTime` | Detailed file, col 55 | Yes when filled — but **empty for marketable** categories (`MXXNN`, `LYNNN`, `LYNYN`) by design. Populated for midpoint / NMLO cells. |
| `ExctdPIOrdWghtdAvgTime`, `ExctdAtQuotOrdWghtdAvgTime`, `ExctdOutQuotOrdWghtdAvgTime` | Detailed file | Average times among PI / at-quote / outside-quote executions only; not a full-cell speed measure. |
| `WghtdAvgExctnTime` | Summary CSV only | **No symbol.** Cannot support stock–month matching. |

There is **no** detailed-file field named share-weighted average execution time for marketable orders. Speed for `LYNYN`/`LYNNN` must be built from the quantity buckets (e.g. share in `<100 μs`, or a midpoint-based approximate average milliseconds, labeled as constructed).

## Available price-quality fields

| Field | Role | Marketable (`LYNYN`/`LYNNN`) | NMLO (`LNNNN`/`LNNYN`) |
|---|---|---|---|
| `AvgEffctvSprdPct` | Percentage effective spread | Filled when there are executions | Empty by rule |
| `AvgEFQPct` | Effective / quoted | Filled when quoted and effective exist | Empty by rule |
| `AvgRealSprdPct*` (5 horizons) | Percentage realized spreads | Filled when there are executions | Filled when there are executions |
| `ExctdOrderAvgQuotSprd`, `ExctdOrderMidPtAvg` | Quoted width and midpoint | Filled for marketable with executions | Midpoint when executable; quoted empty for ordinary NMLO |

## Notional-size and order-type categories

**OrderSize** (notional lower bound): `0, 250, 1000, 5000, 10000, 20000, 50000, 200000`.

**OrderType** codes present in the IEX/NYSE/Arca Aug–Sep files: `MXXNN`, `LYNNN`, `LYNYN`, `LNYNN`, `LNYYN`, `LNNNN`, `LNNYN`. Stop categories are absent.

**LotSizeFlag:** `ODD`, `ROUND` (no `FRACT` in these months).

## Do the data identify price outcomes conditional on speed buckets?

**No.**

A cell reports:

1. how many executed shares fell in each time bucket, and  
2. one share-weighted effective spread (and one EFQ, and one realized-spread vector) for **all** executions in the cell.

You cannot recover \(E[\text{effective spread} \mid \text{time bucket}]\) from these aggregates without strong assumptions that Rule 605 does not justify. Cross-cell comparisons of average speed with average spreads are still valid as **associations between cell-level statistics**.

## Empirical implication for Phase 2

Proceed with a **matched cell-level** pilot on marketable round-lot `LYNYN` (robustness: `LYNNN`) across IEX, NYSE, and Arca. Primary speed margin for IOC is the `<100 μs` share: on share-weighted August–September executions it is about 0.1% at IEX versus about 98% at NYSE and Arca, while almost all marketable IOC volume at all three venues is inside 1 ms. That cross-venue gap is measurable; within-venue speed variation for NYSE/Arca `LYNYN` is tiny.

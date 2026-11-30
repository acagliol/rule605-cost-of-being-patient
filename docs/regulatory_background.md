# Regulatory facts checked for the design

These points were read from the primary documents on 27 November 2026. Staff FAQs are staff views. They are not a Commission rule.

## Dates

- The Commission adopted the amendments on 6 March 2024, Exchange Act Release No. 34-99679, published at 89 FR 26428 (15 April 2024). The amendments were effective on 14 June 2024.
- Release No. 34-104147 extended the compliance date from 14 December 2025 to 1 August 2026. The extension release was effective on 2 October 2025.
- Collection of the amended statistics begins on 1 August 2026. Rule 605(a)(6) gives reporting entities one month after month-end to publish. The August 2026 report was due by the end of September 2026. The October 2026 report is due by 30 November 2026.

## Reporting mechanics

The amended procedures are in the National Market System plan approved in Release No. 34-103939. Detailed monthly files are pipe-delimited ASCII, compressed as zip or gzip, and named `[reporter code][YYYYMM].txt` inside that archive. Exhibit A specifies 55 fields. The August and September IEX files use that header and that field count.

The summary report is a separate CSV. IEX's summary has no symbol dimension.

A record exists only for a symbol, order type, and size cell that had covered orders. Empty cells are left blank. There is no row for an order type that had no covered orders.

## The population that matters for the question

Rule 600 defines executable, for a non-marketable buy order that is not a stop, as a limit price at or above the national best bid during regular trading hours after the primary open. For a non-marketable sell order, the limit price is at or below the national best offer. The timestamp is in milliseconds or finer.

Staff FAQ 27, dated 1 April 2026 and effective with the 1 August 2026 compliance date, states that a non-marketable limit order is categorized when it becomes executable, and that a cancellation before that time is not reflected in the report. A partial cancellation before executability changes the size used to categorize the remaining order.

Realized spreads are reported at 50 milliseconds, 1 second, 15 seconds, 1 minute, and 5 minutes after execution. Time-to-execution buckets for these orders start at the executable timestamp, not at submission.

Effective spread and quoted spread are required for market, marketable limit, marketable IOC, midpoint-or-better, and the corresponding stop-marketable categories. They are not required for executable non-marketable limit orders. The IEX files match that split: `AvgEffctvSprd` and `ExctdOrderAvgQuotSprd` are empty on every `LNNNN` and `LNNYN` row.

## Consequence for the decision model

The file can describe outcomes after an order has already become executable. It cannot describe the orders that were submitted and never met the executable test. A conditional executed-share fraction among covered shares is therefore not the unconditional probability that a submitted passive order executes. For resting orders, the month also leaves a large share of covered size neither executed nor cancelled, so the conditional probability itself is only partly observed. Both limits belong in the partial-identification section.

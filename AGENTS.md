# Project notes for later sessions

Read `RESEARCH_PLAN.md` and `docs/research_log.md` before changing the design.

- The approved question stays. Measurement can be narrowed when the file requires it. Say so in the research log.
- The analysis sample is IEX detailed Rule 605 for August and September 2026. The October 2026 URL currently returns a legacy March 2026 file. Do not pool July or that October file with the revised reports.
- Executed shares over covered shares is not an unconditional execution probability. For resting orders it is not a completed conditional probability either: most covered shares are neither executed nor cancelled in the month.
- Effective spread is empty for order types `LNNNN` and `LNNYN`. That is the rule, not missing data.
- Realized spread is post-execution price movement. Do not call it adverse selection. Do not call a Rule 605 spread implementation shortfall.
- This WRDS account has no 2026 TAQ, intraday indicators, MIDAS, or CRSP. Lagged CRSP ends 31 December 2025. Do not invent those series, and do not commit credentials or WRDS extracts.
- Order-type comparisons are descriptive. The contribution to build is the partial-identification region for the market-versus-passive decision.
- Course PDFs stay outside the repository.

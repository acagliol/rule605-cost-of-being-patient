-- Lagged CRSP characteristics for a later robustness merge.
-- Verified on the Bocconi WRDS account on 27 November 2026:
--   crsp.dsf and crsp.msf end on 2024-12-31.
--   crsp.stkdlysecuritydata ends on 2025-12-31.
--   There are no 2026 rows.
-- This extract cannot measure August-October 2026 liquidity.
-- Daily bid and ask in this table are closing quotes, not the
-- duration-weighted intraday quoted spread from the course.
-- The ticker-history join still has to be checked for duplicate
-- and date-valid matches before it is used. Do not export this
-- result into the public repository.

select max(dlycaldt) as max_date
from crsp.stkdlysecuritydata;

select
    h.permno,
    h.ticker,
    h.primaryexch,
    h.secinfostartdt,
    h.secinfoenddt,
    d.dlycaldt,
    d.dlyprc,
    d.dlycap,
    d.dlyvol,
    d.dlyret,
    d.dlybid,
    d.dlyask
from crsp.stkdlysecuritydata d
join crsp.stksecurityinfohist h
    on d.permno = h.permno
   and d.dlycaldt >= h.secinfostartdt
   and (h.secinfoenddt is null or d.dlycaldt <= h.secinfoenddt)
where d.dlycaldt = date '2025-12-31';

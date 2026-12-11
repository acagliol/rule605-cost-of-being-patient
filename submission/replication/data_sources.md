# Public Rule 605 data sources

Sample months: **202608** and **202609** only. Do not pool July (legacy) or the misposted IEX “October” zip (legacy March content).

## Download URLs

| Venue | Pattern |
|---|---|
| IEX | `https://storage.googleapis.com/iex/regulation/605/reports/IEXG_{YYYYMM}.zip` |
| NYSE | `https://public.s3.com/rule605/nyse/XNYS{YYYYMM}.zip` |
| NYSE Arca | `https://public.s3.com/rule605/nyse/ARCX{YYYYMM}.zip` |

IEX also publishes reports from its Rule 605 page: https://www.iex.io/resources/regulation/605

## SHA-256 (working copies used for the essay, Nov 2026)

| File | SHA-256 | Bytes |
|---|---|---|
| `IEXG_202608.zip` | `4130e2e0aff1f0a30fbdadfa3662f205769f64d5c1b446e09ae3de548fb467bc` | 28378545 |
| `IEXG_202609.zip` | `5274e5b5f82a81b4401d3ecd5ab8cc147b975f751c563128f0426a63a2e41856` | 29595176 |
| `XNYS202608.zip` | `386c3a63548e028ac601d261f14b08107d179876f8e6768d86b5431f393a2a5d` | 29285778 |

Re-download before replication if exchange postings are restated; document any hash change.

## Local layout

```text
replication/data/raw/rule605/iex/
replication/data/raw/rule605/nyse/
replication/data/raw/rule605/nyse_group/
```

Exchange zip files are **not** redistributed in this package.

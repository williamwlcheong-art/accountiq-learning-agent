# AccountIQ quarterly market intelligence

This directory contains versioned New Zealand macroeconomic and sector-scale
snapshots used by valuation and bank credit reports.

- `index.json` identifies the current snapshot.
- Snapshot files are immutable after publication. Corrections create a new
  snapshot and update the index rather than silently rewriting a report basis.
- Numeric measures use primary official sources and retain their period, unit,
  source identifier, method and limitations.
- Private-industry measures are described as **sector turnover/scale proxies**,
  not market capitalisation. They are not an estimate of listed-equity value,
  enterprise value or a subject company's addressable market.
- The normal review cadence is quarterly, after the March, June, September and
  December source releases are available.

To reproduce the sector-turnover check, download the workbook linked by the
snapshot's `source_audit` and read the manufacturing total from the separate
Stats NZ release-at-a-glance table. For the September 2026 vintage, run

```bash
venv/bin/python scripts/audit_market_bfd.py \
  --snapshot sector_reports/quarterly/2026-q4-2026-12-17.json \
  --workbook /path/to/business-financial-data-september-2026-quarter.xlsx \
  --published-manufacturing-latest 37421
```

The check validates the workbook hash, quarterly labels and sector observations.
The separately published manufacturing total is supplied from the release page
and checked against the snapshot's documented value. The broad education series
is checked as a comparator, and ECE structural measures require their own source
review. This command does not update a snapshot.

To verify monthly and annual goods-trade observations, download the workbook
identified by `source_audit.trade_workbook_audit.source_url` and run

```bash
venv/bin/python scripts/audit_market_trade.py \
  --snapshot sector_reports/quarterly/2026-q4-2026-12-21-r2.json \
  --workbook /path/to/overseas-merchandise-trade-november-2026.xlsx
```

The audit checks the workbook hash, all chart observations, the monthly
indicator and the three annual context values against Table 1.02. The
21 December first revision has incorrect annual column mappings. Use r2.


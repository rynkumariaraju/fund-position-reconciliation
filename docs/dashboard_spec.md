# Power BI dashboard spec: position reconciliation

Practice project. The data is synthetic. This spec tells you what to build in Power BI (or Tableau) on top of the files in `output/`. The dashboard itself has not been built yet.

## Data sources
- `output/reconciliation_detail.csv`: one row per fund and security, with quantities, market values, `qty_diff`, `mv_diff`, `break_type`, and `comment`.
- `output/reconciliation_summary.csv`: one row per fund, with counts of positions compared, matched, and breaks, plus gross market value difference.

## Pages
1. **Overview.** Cards: positions compared, matched, breaks, gross market value difference. Bar chart: breaks by fund.
2. **Break detail.** Table filtered to `break_type <> MATCHED`. Columns: fund, CUSIP, security name, break type, quantity difference, market value difference, comment. Slicer on break type.
3. **Trend (once you have more than one as-of date).** Breaks by `as_of_date` to show whether breaks are recurring.

## Suggested measures (DAX)
```
Positions Compared = COUNTROWS('reconciliation_detail')
Breaks = CALCULATE(COUNTROWS('reconciliation_detail'), 'reconciliation_detail'[break_type] <> "MATCHED")
Break Rate = DIVIDE([Breaks], [Positions Compared])
Gross MV Difference = SUMX('reconciliation_detail', ABS('reconciliation_detail'[mv_diff]))
```

## Checks before you publish the dashboard
- The sum of `matched` and `breaks` in the summary equals `positions_compared` for each fund.
- The detail file has 19 rows and the summary has 3 rows (one per fund).
- Each planted break in `data/generate_sample_data.py` appears once in the break detail.

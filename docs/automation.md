# Planned automation (GitHub Actions) – not enabled yet

Nothing is scheduled yet; no repository has been created. Proposed workflows (in `.github/workflows/`, with `workflow_dispatch` only until approved):

| Workflow | When (Europe/Stockholm) | Steps |
|---|---|---|
| `daily-trigger-check.yml` | trading days ~18:15 (after the Xetra close) | `cli.py fetch-prices` → compute triggers, drawdowns, VIX → evaluate rules (drop tranches, fear tranche, caps) → queue signals for the next close → append trades/cash flows to the ledger → commit |
| `weekly-snapshot.yml` | Friday evening | `cli.py snapshot` → `cli.py returns` (TWR, XIRR vs benchmark) → commit |
| monthly (inside daily) | first trading day of the month | contribution row (parked in XEON), dial evaluation, trims, rebalancing check |
| quarterly (inside daily) | first trading day of Jan/Apr/Jul/Oct | refresh volatilities/triggers (frozen until next quarter), calendar rebalance, thesis checks |

Rules for automation: scheduled jobs only **append** ledger rows; they never edit history; a failed data fetch aborts the run without writing anything; secrets are not needed (all sources are public). Publishing to the website (Astro on Cloudflare Pages) rebuilds from git.

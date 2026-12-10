# Site spec – "Adjust" panel (what-if sliders)

*Draft, 2026-12-10. Keep it simple. Fictional, paper-money, educational portfolio; not investment advice.*

## Purpose
Let a visitor ask "what if the rules were slightly different?" with a few bounded sliders, and see the result **next to the official portfolio**. It is a personal experiment in the visitor's browser, nothing else.

## Principles
1. **Everyone sees the official default by default.** No URL parameters and nothing in localStorage → the page shows the official portfolio only (sliders at their defaults).
2. **Client-side only.** Slider values live in the visitor's browser (`localStorage` key `op-adjust:<portfolio>`) and can be shared via **URL parameters** (e.g. `?btc_weight=4&min_invested=0.6`). Nothing is sent to a server, no account, no tracking of slider values.
3. **Never changes the official ledger.** The panel reads a copy of the config; it writes nothing to `ledger/` or `portfolio.config.yaml`.
4. **Official changes only via a dated changelog entry** (and a rulebook version bump). A popular slider setting is not a rule change.
5. **Clearly labelled.** The adjusted column carries the label *"What-if / hindsight on past prices – not a track record, not the official portfolio"*.

## Sliders (bounds come from the config, not from site code)
Defined in `portfolio.config.yaml` → section **`adjustable.params`** (`id, label, unit, min, max, step, default, applies_to`):

| id | Slider | Range | Default (= official) |
|---|---|---|---|
| `btc_weight` | Bitcoin weight (% of strategy mix) | 0–12 | 8 |
| `min_invested` | Minimum invested share (dial floor) | 50–70 % | 50 % |
| `ai_theme_shift` | AI theme weight shift (pp of mix, pro rata over VVSM, GRID, VPN, NUKL) | −5 … +5 | 0 |
| `monthly_contribution` | Monthly contribution (SEK, parked in XEON until a buy signal) | 0–30,000 | 10,000 |
| `trigger_base_drop` | Drop-trigger base | 8–12 % | 10 % |

Rules for weight sliders: the change is compensated by spreading the difference over the other strategy rows **pro rata**, so the strategy weights still sum to 100. Instrument caps and theme caps from the config still apply.

## Page layout
* Left / top: the sliders (one per `adjustable.params` entry) + buttons **Reset to official** and **Copy share link**.
* Below: two columns side by side:
  * **Official portfolio** – real ledger values (TWR, XIRR, max drawdown, holdings). Empty / "not launched yet" until launch.
  * **Your what-if** – only shown when at least one slider differs from its default; shows the adjusted 12-month **hindsight** (TWR, XIRR, max drawdown, end value) and the adjusted launch-day allocation, with the label from principle 5. The benchmark line is shown in both columns.
* A short note lists the changed parameters, e.g. "Bitcoin weight 4 % (official 8 %)".

## Where the numbers come from
* Engine: `python engine/cli.py adjust --set btc_weight=4 --set min_invested=0.6` (`engine/adjust.py`). It validates values against the `adjustable` bounds (out-of-range → error), applies them to an **in-memory copy** of the config and runs the same v2.1 engine twice: official vs adjusted. Output: `<data cache>/adjust_whatif.json` with both results.
* Two implementation options for the site (decide later):
  1. **Precomputed grid (recommended, simplest):** a build job runs `adjust` for the discrete slider steps and stores a small JSON of results (derived numbers only, no raw third-party data). The static site looks up the nearest grid point. With the steps above the grid is 13 × 5 × 11 × 31 × 5 – too large if fully combined; precompute one-slider-at-a-time variations plus a coarse combined grid, or
  2. Port the engine to run in the browser (TypeScript/WebAssembly). Only if option 1 proves insufficient.
* Sanity check already done (engine, 2026-12-08 window): default sliders reproduce the official hindsight exactly (TWR +10.45 % under v2.2, trend-filter variant B).

## Accessibility / UX
* Sliders show value + unit; keyboard operable; the share link is plain text.
* Mobile: stack the two columns.

## Out of scope
No saving to accounts, no leaderboard, no changing of instruments, no leverage/shorting options.

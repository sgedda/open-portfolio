## For beginners

This panel counts **past** episodes when markets looked **similar to today** (same “bucket” labels), then asks how the **S&P 500 price index** moved over the next **six** and **twelve calendar months**. We use **price only** (Yahoo Finance `^GSPC`, **no dividends**) — not the portfolio’s global benchmark.

Words like **“historically”** and **“in the past”** mean exactly that. This is **not** a prediction and **not** advice to buy or sell.

## How we avoid double-counting

We sample **month-end** dates and keep episodes **at least six months apart**, so a long crisis does not inflate **n**. Rows with **n &lt; 10** are flagged **low confidence**.

## Caveats

- **Small samples** — especially for rare combinations — can swing a lot.
- **History may not repeat** — see [Why the past may not repeat](/indicators/why-the-past-may-not-repeat/).
- **US only** — not ACWI, not your home currency.
- **CAPE** is included to show that slow valuation often **does not** line up with 12-month price moves — that mismatch is intentional context.

## Rules

Open Portfolio **v2.2** still uses only **VIX** (fear tranche, §4a) and **Shiller CAPE** (valuation dial, §5). This study **does not** feed any rule.
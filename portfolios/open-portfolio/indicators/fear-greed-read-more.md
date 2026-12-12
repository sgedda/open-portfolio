## For beginners

This gauge tries to summarise **how scared or excited markets feel** in one number from 0 to 100. **Lower** readings mean more **fear**; **higher** readings mean more **greed**. It is a teaching tool on Open Portfolio — **not** a buy or sell signal.

We built **our own** composite and publish the ingredients. It is **inspired by** popular “fear and greed” dashboards but is **not** CNN’s proprietary Fear & Greed Index.

## How we score it

For each input below we ask: where does today’s reading sit versus the **last five years**? That becomes a 0–100 percentile. When a higher raw number means more fear (for example a wider credit spread), we **flip** the score so that fear still maps to a **low** greed reading. We then take the **simple average**, round to a whole number, and map the result to the labels Extreme fear / Fear / Neutral / Greed / Extreme greed.

## Limits

- Past five years may not represent the next crisis or bubble.
- Components are **US-heavy** and may miss European or Swedish specifics.
- Revisions to FRED and Yahoo data can shift history slightly on refetch.
- One composite number hides disagreement between inputs.

## Open Portfolio rules

Published rules (**v2.2**) still use only **Shiller CAPE** (valuation dial) and the **VIX** (fear tranche). This gauge is **information only**.
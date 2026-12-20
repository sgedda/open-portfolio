# Live price sources (Open Portfolio)

Educational fiction site only. This document records the licence basis for the `/api/live-quotes` Cloudflare Pages Function.

## Chosen sources

### 1. European Central Bank — euro foreign exchange reference rates (FX)

- **Use:** Convert Xetra EUR quotes into SEK; derive USD→SEK for any USD-denominated delayed trades.
- **Feed:** `https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml` (no API key).
- **Terms URL:** https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html
- **Quoted licence (Copyright section):** “users of this website may make free use of the information … (1) … **the ECB must be cited as the source**. (2) … (3) **If the information is modified by the user … this must be stated explicitly.**”
- **Our modification (condition 3):** Non-EUR prices are converted to SEK using ECB EUR/USD and EUR/SEK reference rates; the live estimate UI states this explicitly.
- **Note:** Reference rates are updated on ECB working days (~16:00 CET); not intraday FX.

### 2. Deutsche Börse — MiFID II Xetra delayed post-trade (ETF / ETP prices on Xetra)

- **Use:** Last trade price (15-minute delayed) for UCITS/ETC holdings and XEON on Xetra, and benchmark ISIN `IE00B6R52259` (IUSQ).
- **Feed:** `https://mfs.deutsche-boerse.com/api/DETR-posttrade` → `DETR-posttrade-daily-*.json.gz` and recent minute files (no API key).
- **Overview URL:** https://www.mds.deutsche-boerse.com/mds-en/real-time-data/Delayed-data
- **Terms URL:** https://mfs.deutsche-boerse.com/DETR-posttrade (on-page licence)
- **Quoted licence (excerpt):** grants a “non-exclusive, non-transferable and non-sublicensable right … **free of charge**” if the user “**does not commercialize** the Delayed Data”; commercialization includes onward dissemination **for a fee** or paid value-added services using the data.
- **Attribution:** ~15-minute delay, cite Deutsche Börse. On-page notice matches the licence: do not commercialise the data (including onward dissemination for a fee or fee-based value-added services).

## Not used

| Candidate | Verdict |
|-----------|---------|
| **LSEG / XLON delayed** | **Not used.** Schedule B (https://www.londonstockexchange.com/content/dam/lse/en_us/documents/pricing-and-policies/schedule-b-market-data-policy-january-2027.pdf): **1.5** “To benefit from the additional rights in this Schedule, an **Order Form must be submitted** to the relevant Exchange and **executed** for the relevant Licensable Activity, **irrespective of whether a Licensable Activity has Charges associated with it or not**.” **3.3.6** redistribution licence charges are waived only “**Where approved in writing in advance by the Exchange**” (and only in listed cases such as no commercial benefit). We have **no** written waiver or Order Form → **BTCW is excluded** from the live estimate. |
| **Yahoo Finance** | **Rejected** — not shown in the live block; ledger Yahoo closes are not republished. |
| **Cboe VIX (live)** | **Not live** — display/redistribution licence required for public websites. |
| **Paid APIs** | Out of scope without API keys and Sebastian’s OK. |

## Instrument coverage

| Category | Instruments |
|----------|-------------|
| **Live (Xetra delayed)** | Xetra-listed holdings, XEON, benchmark IUSQ. |
| **Excluded from live estimate** | **BTCW** (LSE — no permitted source); any holding without a recent Xetra delayed trade. |
| **Never in live block** | Yahoo-sourced ledger prices; VIX. |

The portfolio total in the live block is **partial** when holdings are excluded: it sums only instruments with permitted delayed prices.
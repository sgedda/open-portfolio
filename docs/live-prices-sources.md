# Live price sources (Open Portfolio)

Educational fiction site only. This document records the licence basis for the `/api/live-quotes` Cloudflare Pages Function.

## Chosen sources (step 1)

### 1. European Central Bank — euro foreign exchange reference rates (FX)

- **Use:** Convert Xetra EUR quotes and LSE USD quotes into SEK for live estimates.
- **Feed:** `https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml` (no API key).
- **Terms URL:** https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html
- **Quoted licence (Copyright section):** “users of this website may make free use of the information obtained directly from it subject to the following conditions: (1) When such information is distributed or reproduced, it must appear accurately and the ECB must be cited as the source. (2) … (3) If the information is modified by the user … this must be stated explicitly.”
- **Note:** Reference rates are updated on ECB working days (~16:00 CET); not intraday FX.

### 2. Deutsche Börse — MiFID II Xetra delayed post-trade (ETF / ETP prices on Xetra)

- **Use:** Last trade price (15-minute delayed) for all UCITS/ETC holdings listed on Xetra, cash fund XEON, and benchmark ISIN `IE00B6R52259` (IUSQ).
- **Feed:** File service `https://mfs.deutsche-boerse.com/api/DETR-posttrade` → latest `DETR-posttrade-*.json.gz` (no API key).
- **Overview URL:** https://www.mds.deutsche-boerse.com/mds-en/real-time-data/Delayed-data
- **Terms URL:** https://mfs.deutsche-boerse.com/DETR-posttrade (on-page licence)
- **Quoted licence (excerpt):** DBAG grants the Delayed Data User a “non-exclusive, non-transferable and non-sublicensable right … free of charge” provided the user “does not commercialize the Delayed Data”; commercialization includes onward dissemination **for a fee** or paid value-added services using the data.
- **Attribution / display:** Show 15-minute delay, cite Deutsche Börse, and include the provider’s onward-dissemination notice on the live estimate block (see function response `no_redistribution_notice`).

### 3. London Stock Exchange Group — MiFID II XLON delayed post-trade (BTCW)

- **Use:** 15-minute delayed last trade for `GB00BJYDH287` (BTCW on LSE).
- **Feed:** `https://dmd.lseg.com/api/web/files` and `https://dmd.lseg.com/api/web/download?fileName=…` (no API key; same endpoints as the public DMD portal).
- **Portal URL:** https://dmd.lseg.com/
- **Terms (market data policy excerpt):** https://www.londonstockexchange.com/content/dam/lse/en_us/documents/pricing-and-policies/schedule-b-market-data-policy-january-2027.pdf — fee waiver may apply where “Delayed Data and/or After Midnight Data” is redistributed and “no commercial benefit is received (excluding where a general charge for access to the Service)”.
- **User-facing DMD terms (summarised on portal):** Delayed Data is provided “as is”, for information only; onward distribution **for a fee** requires an LSEG licence.

## Not used / fallback only

| Candidate | Verdict |
|-----------|---------|
| **Yahoo Finance** | **Rejected** — site terms restrict republishing/scraping for third-party display (see rulebook data policy). |
| **Cboe VIX (live index)** | **Not live** — Cboe index redistribution on public websites requires a data/display licence (“Delayed Open Website” under Cboe Global Markets North American Data Policies); free CSV history is not licensed for republishing live values. Pinned `indicators.json` VIX remains official for rules context. |
| **Paid APIs** (Polygon, Twelve Data, etc.) | Not evaluated beyond free tier; would need accounts/API keys → out of scope without Sebastian’s approval. |

## Instrument coverage

| Venue | Instruments |
|-------|-------------|
| **Live (delayed)** | All ledger holdings with Xetra listings via ISIN in Deutsche Börse post-trade files; benchmark `BENCH` / IUSQ; reserve `XEON`. |
| **Live (XLON delayed)** | `BTCW` only. |
| **Ledger fallback** | Any ISIN with no qualifying trade in the latest delayed file window; **VIX** (not a holding; not republished live). |

Fallback rows use the last ledger/snapshot price and date from `live_quote_inputs.json` — never an unlabelled guess.
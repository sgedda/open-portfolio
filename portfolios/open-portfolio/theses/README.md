# Theses

One file per satellite theme (v2). Every file has: thesis, falsification test (what would prove it wrong), sizing rationale, instrument, risks. The falsification tests are run every quarter (rulebook §9). Thresholds marked *(our choice)* are judgement calls made by the author, not industry standards – they can be changed only through the changelog.

Market statistics quoted in each file come from `volatility.md` (real data, Yahoo Finance, fetched 2026-12-10) and `data/`. Correlations are 1-year daily-return correlations from the same files (non-synchronous closing times, so slightly understated).

| Theme | Strategy weight (of mix) / cap (NAV) | File |
|---|---|---|
| AI infrastructure (VVSM, GRID, VPN, NUKL) – largest | 26 % / 32 % | `ai-infrastructure.md` |
| Energy-transition materials (copper + rare earths merged; COPX) | 6 % / 10 % | `energy-transition-materials.md` |
| Longevity & healthcare innovation | 6 % / 10 % | `longevity-healthcare.md` |
| Bitcoin | 8 % / 12 % | `bitcoin.md` |
| Gold | 10 % / 15 % | `gold.md` |
| Emerging growth (India) | 5 % / 9 % | `emerging-growth-india.md` |
| Overflow: small-cap value regions (ZPRV, AVWS, ZPRX) | 0 % (fills what the dial leaves above the 20 % reserve) / 10, 12, 8 % | `value-regions-overflow.md` |

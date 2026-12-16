# Cloudflare Pages Functions

Deploy with **build output** `site/dist` and **Functions directory** `functions/` (repository root).

```bash
cd site && npm run build
npx wrangler pages dev site/dist --port 8788
```

`GET /api/live-quotes` fetches ECB FX + Deutsche Börse Xetra delayed post-trade + LSEG XLON delayed post-trade, caches ~10 minutes, and never writes to the ledger.

See [docs/live-prices-sources.md](../docs/live-prices-sources.md) for licence citations.
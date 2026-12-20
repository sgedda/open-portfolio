export const CACHE_TTL_SECONDS = 600; // 10 minutes

/** Bump when live-quotes logic or inputs change — invalidates Workers cache across deploys. */
export const LIVE_QUOTES_CACHE_VERSION = "10";

/** Cloudflare free plan: 50 subrequests per invocation (safe cap for upstream fetches). */
/** Includes ASSETS + ECB + file list + late-session minute files (≤36). */
export const WORKER_SUBREQUEST_LIMIT = 42;

export const ECB_DAILY_XML =
  "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml";

export const DB_XETRA_API = "https://mfs.deutsche-boerse.com/api/DETR-posttrade";
export const DB_DOWNLOAD = "https://mfs.deutsche-boerse.com/api/download/";

export const DELAY_MINUTES = 15;

export const ATTRIBUTION = {
  ecb: "European Central Bank (euro foreign exchange reference rates)",
  db: "Deutsche Börse AG — Xetra delayed post-trade (MiFID II Art. 13)",
};

export const NO_REDISTRIBUTION_NOTICE =
  "Deutsche Börse delayed data may not be commercialised, including onward dissemination for a fee or as part of fee-based value-added services. Show attribution and the ~15-minute delay.";
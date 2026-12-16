export const CACHE_TTL_SECONDS = 600; // 10 minutes

export const ECB_DAILY_XML =
  "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml";

export const DB_XETRA_API = "https://mfs.deutsche-boerse.com/api/DETR-posttrade";
export const DB_DOWNLOAD = "https://mfs.deutsche-boerse.com/api/download/";

export const LSEG_FILES_API = "https://dmd.lseg.com/api/web/files";
export const LSEG_DOWNLOAD_API = "https://dmd.lseg.com/api/web/download";

export const DELAY_MINUTES = 15;

export const ATTRIBUTION = {
  ecb: "European Central Bank (euro foreign exchange reference rates)",
  db: "Deutsche Börse AG — Xetra delayed post-trade (MiFID II Art. 13)",
  lseg: "London Stock Exchange Group — XLON delayed post-trade (MiFID II Art. 13)",
};

export const NO_REDISTRIBUTION_NOTICE =
  "Delayed prices are shown for your personal viewing on this page only. Do not redistribute or resell this data. Source terms prohibit onward commercial use.";
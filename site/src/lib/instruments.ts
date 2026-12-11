import fs from "node:fs";
import path from "node:path";

export type InstrumentMeta = {
  id: string;
  role: string;
  role_label: string;
  theme: string;
  name: string;
  isin: string;
  ticker: string;
  exchange: string;
  currency: string;
  issuer: string;
  holds_plain_en: string;
};

export function loadInstruments(): Record<string, InstrumentMeta> {
  const p = path.join(process.cwd(), "public", "data", "instruments.json");
  if (!fs.existsSync(p)) return {};
  return JSON.parse(fs.readFileSync(p, "utf8"));
}

export function getInstrument(id: string, map: Record<string, InstrumentMeta>): InstrumentMeta | undefined {
  return map[id] || map[id === "ACWI" ? "BENCH" : id];
}
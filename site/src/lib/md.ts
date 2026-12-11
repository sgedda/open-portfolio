import fs from "node:fs";
import path from "node:path";

const ROOT = path.join(process.cwd(), "..");

export function readPortfolioMd(rel: string): string {
  return fs.readFileSync(path.join(ROOT, "portfolios/open-portfolio", rel), "utf8");
}

export function loadJson<T>(name: string): T {
  const p = path.join(import.meta.dirname, "../../public/data", name);
  if (!fs.existsSync(p)) return {} as T;
  return JSON.parse(fs.readFileSync(p, "utf8"));
}
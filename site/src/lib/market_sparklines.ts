import fs from "node:fs";
import path from "node:path";

export type SparkPoint = { date: string; value: number };

const SPARK_DIR = path.join(import.meta.dirname, "../../public/data/indicators/sparklines");

export function loadAllSparklines(): Record<string, Record<string, SparkPoint[]>> {
  const merged: Record<string, Record<string, SparkPoint[]>> = {};
  if (!fs.existsSync(SPARK_DIR)) return merged;
  for (const name of fs.readdirSync(SPARK_DIR)) {
    if (!name.endsWith(".json")) continue;
    const chunk = JSON.parse(fs.readFileSync(path.join(SPARK_DIR, name), "utf8"));
    Object.assign(merged, chunk);
  }
  return merged;
}

export function sparklineForIndicator(
  all: Record<string, Record<string, SparkPoint[]>>,
  id: string,
  preferWindow = "5y",
): SparkPoint[] {
  const box = all[id];
  if (!box) return [];
  return box[preferWindow] || box["1y"] || box["5y"] || (Object.values(box)[0] as SparkPoint[]) || [];
}
import { crashTakeawayOneLine } from "../src/lib/crash_lab_plain";

const covid = {
  total_return: 0.0171,
  bh_total_return: 0.002,
  static_8020_total_return: 0.01,
  max_drawdown: -0.3208,
  bh_max_drawdown: -0.3337,
  static_8020_max_drawdown: -0.28,
};
const line = crashTakeawayOneLine("COVID", covid);
if (!line.includes("less far than")) {
  console.error("expected less far than B&H for COVID", line);
  process.exit(1);
}
if (line.includes("farther than buy-and-hold") && covid.max_drawdown > covid.bh_max_drawdown) {
  console.error("inconsistent", line);
  process.exit(1);
}
console.log("crash takeaway selftest ok");
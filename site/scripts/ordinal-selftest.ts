import { formatOrdinal } from "../src/lib/ordinal.ts";

const cases: [number, string][] = [
  [1, "1st"],
  [2, "2nd"],
  [3, "3rd"],
  [4, "4th"],
  [11, "11th"],
  [12, "12th"],
  [13, "13th"],
  [21, "21st"],
  [22, "22nd"],
  [23, "23rd"],
  [43, "43rd"],
  [71, "71st"],
  [77, "77th"],
  [100, "100th"],
];

let failed = 0;
for (const [n, want] of cases) {
  const got = formatOrdinal(n);
  if (got !== want) {
    console.error(`formatOrdinal(${n}) = ${got}, want ${want}`);
    failed++;
  }
}
process.exit(failed ? 1 : 0);
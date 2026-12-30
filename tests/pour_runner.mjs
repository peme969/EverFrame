// Used by test_pour.py: node pour_runner.mjs <folder> <season> <fraction> [...]
import { readFileSync, writeFileSync } from "node:fs";
import { pour, readGlow, reveal } from "../site/pour.js";

const [dir, season, ...fractions] = process.argv.slice(2);
const read = (p) => new Uint8ClampedArray(readFileSync(p));
const bin = readFileSync(new URL("../site/banner/winter/glow.bin", import.meta.url));
const glow = readGlow(bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength));
const looks = JSON.parse(readFileSync(new URL("../assets/looks.json", import.meta.url)));
const empty = read(`${dir}/empty.raw`);
for (const f of fractions) {
  const out = new Uint8ClampedArray(empty.length);
  if (season === "winter") pour(empty, out, Number(f), read(`${dir}/ice.raw`), glow);
  else reveal(empty, read(`${dir}/full.raw`), read(`${dir}/seen.raw`), out, Number(f), looks[season]);
  writeFileSync(`${dir}/${f}.raw`, out);
}

// Used by test_pour.py: node pour_runner.mjs <folder> <fraction> [...]
import { readFileSync, writeFileSync } from "node:fs";
import { pour, readGlow } from "../site/pour.js";

const [dir, ...fractions] = process.argv.slice(2);
const read = (p) => new Uint8ClampedArray(readFileSync(p));
const bin = readFileSync(new URL("../site/banner/glow.bin", import.meta.url));
const glow = readGlow(bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength));
const empty = read(`${dir}/empty.raw`), ice = read(`${dir}/ice.raw`);
for (const f of fractions) {
  const out = new Uint8ClampedArray(empty.length);
  pour(empty, out, Number(f), ice, glow);
  writeFileSync(`${dir}/${f}.raw`, out);
}

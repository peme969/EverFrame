// Fills the bar. These are _pour_ice and _reveal from draw.py for the browser, so the
// preview matches the real banner. tests/test_pour.py compares them.

export const WIDTH = 2560, HEIGHT = 1440;
export const BAR = { left: 684, right: 1872 };
const TOP = 701, RIM_TOP = 694, STRAIGHT_LEFT = 720, STRAIGHT_RIGHT = 1837, CAP = 36, MIN_FILL = 2 * CAP;

// The part of the picture that the ice and its light can touch.
export const REGION = { x: 684, y: RIM_TOP, w: 1278, h: 106 };
const ICE = { w: 1188, h: 77 }, TIP = { w: 126, h: 99 }, RIM_ROWS = 106, FLAKE_W = 58;
const N_TOP = TOP - RIM_TOP;

const clamp = (v, lo = 0, hi = 1) => v < lo ? lo : v > hi ? hi : v;

// Splits glow.bin, which tools/build_site_assets.py writes.
export function readGlow(buffer) {
  const all = new Int16Array(buffer);
  const tip = TIP.w * TIP.h * 3, rim = RIM_ROWS * 3;
  return { tip: all.subarray(0, tip), rim: all.subarray(tip, tip + rim), flake: all.subarray(tip + rim) };
}

export const tipAt = (fraction) => BAR.left + Math.max(Math.round((BAR.right - BAR.left) * clamp(fraction)), MIN_FILL);

/** empty and out are RGBA pixels of REGION. ice is RGBA pixels of the full ice layer. */
export function pour(empty, out, fraction, ice, glow) {
  const { w, h } = REGION;
  const tip = tipAt(fraction), bodyEnd = tip - CAP;
  const img = new Float32Array(w * h * 3);
  for (let i = 0, j = 0; i < empty.length; i += 4) { img[j++] = empty[i]; img[j++] = empty[i + 1]; img[j++] = empty[i + 2]; }

  // Blue tint on the glass rim beside the ice. The snow above stays white.
  for (let cx = 0; cx < w; cx++) {
    const x = cx + REGION.x;
    const end = clamp((STRAIGHT_RIGHT + 10 - x) / 20);
    const topSpan = clamp((tip + 10 - x) / 50) * clamp((x - 1010) / 45) * end;
    const span = x >= STRAIGHT_LEFT && x < bodyEnd ? clamp((x - STRAIGHT_LEFT) / 20) * end : 0;
    for (let y = 0; y < h; y++) {
      let k = span;
      const at = y * w + cx;
      if (y < N_TOP) k = topSpan && topSpan * clamp((150 - (empty[at * 4] + empty[at * 4 + 1] + empty[at * 4 + 2]) / 3) / 30);
      if (k) for (let c = 0; c < 3; c++) img[at * 3 + c] += glow.rim[y * 3 + c] * k;
    }
  }

  // The ice itself. The round left end is already part of the scene.
  for (let y = 0; y < ICE.h; y++) for (let x = STRAIGHT_LEFT; x < bodyEnd; x++) for (let c = 0; c < 3; c++) {
    img[((y + N_TOP) * w + x - REGION.x) * 3 + c] = ice[(y * ICE.w + x - BAR.left) * 4 + c];
  }

  // Rounded tip, plus the light it throws forward into the glass.
  const x0 = tip - CAP;
  for (let y = 0; y < TIP.h; y++) {
    const row = y + N_TOP, plainAt = (row * w + 1300 - REGION.x) * 4;
    for (let i = 0; i < TIP.w; i++) {
      const x = x0 + i, cx = x - REGION.x;
      if (cx >= w) break;
      let k = i <= CAP ? 1 : clamp((BAR.right + 4 - x) / 30);
      if (y + TOP >= 776) k *= 1 - clamp((x - 1825) / 12);
      const mix = clamp(CAP + 0.5 - Math.hypot(i, y + TOP - 739)) * clamp((x - 1825) / 10);
      const at = row * w + cx;
      for (let c = 0; c < 3; c++) {
        img[at * 3 + c] = empty[at * 4 + c] * (1 - mix) + empty[plainAt + c] * mix + glow.tip[(y * TIP.w + i) * 3 + c] * k;
      }
    }
  }

  // A whole snowflake always sits just behind the tip, blended into the ice.
  const start = Math.max(bodyEnd - FLAKE_W, STRAIGHT_LEFT), skip = FLAKE_W - (bodyEnd - start);
  for (let y = 0; y < ICE.h; y++) for (let x = start; x < bodyEnd; x++) {
    const t = clamp((x - start) / 14), at = ((y + N_TOP) * w + x - REGION.x) * 3, from = (y * FLAKE_W + skip + x - start) * 3;
    for (let c = 0; c < 3; c++) img[at + c] = img[at + c] * (1 - t) + glow.flake[from + c] * t;
  }

  for (let i = 0, j = 0; i < out.length; i += 4) { out[i] = img[j++]; out[i + 1] = img[j++]; out[i + 2] = img[j++]; out[i + 3] = 255; }
}

/* ---------- spring, summer and autumn ---------- */

// Where the picture of the full bar sits in the banner.
export const FULL = { x: 560, y: 560, w: 1440, h: 270 };
const MIDDLE = 739, RADIUS = 38.5, MIN_REVEAL = 77;
const smooth = (low, high, x) => { const t = clamp((x - low) / (high - low)); return t * t * (3 - 2 * t); };

/** empty, full and out are RGBA pixels of FULL. seen says how much of the bar shows past what lies on it. */
export function reveal(empty, full, seen, out, fraction, { glow, edge }) {
  const tip = BAR.left + Math.max(Math.round((BAR.right - BAR.left) * clamp(fraction)), MIN_REVEAL);
  for (let j = 0, i = 0; j < FULL.h; j++) {
    const y = j + FULL.y - MIDDLE, height = Math.abs(y) / RADIUS;
    for (let k = 0; k < FULL.w; k++, i += 4) {
      const x = k + FULL.x;
      const inTube = clamp(0.5 - (Math.hypot(x - clamp(x, BAR.left + RADIUS, BAR.right - RADIUS), y) - RADIUS));
      const fill = Math.hypot(x - clamp(x, BAR.left + RADIUS, tip - RADIUS), y) - RADIUS;
      const inFill = clamp(0.5 - fill);
      const show = inFill * inTube + smooth(tip + 45, tip - 45, x) * (1 - inTube);
      const atTip = fraction >= 1 ? 0 : inTube * seen[i / 4] / 255 * clamp((x - (tip - RADIUS)) / 20);
      let dark = 1, rim = 0, ahead = 0;
      if (atTip) {
        dark = 1 - 0.42 * Math.exp(Math.min(fill, 0) / 7) * atTip * inFill;
        rim = 0.8 * Math.exp(-(((fill + 1.4) / 1.25) ** 2)) * atTip * (1 - 0.35 * height);
        ahead = 0.5 * Math.exp(-Math.max(x - tip, 0) / 34) * smooth(1.05, 0.2, height) * (1 - inFill) * atTip;
      }
      for (let c = 0; c < 3; c++) {
        let v = (empty[i + c] + (full[i + c] - empty[i + c]) * show) * dark;
        v += (edge[c] - v) * rim;
        out[i + c] = v + glow[c] * ahead;
      }
      out[i + 3] = 255;
    }
  }
}

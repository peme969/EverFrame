// The live banner on the home page. It draws the same picture as winter.py.
import { HEIGHT, REGION, WIDTH, pour, readGlow } from "/pour.js";

// Same as settings.toml. tests/test_site.py checks that they match.
const HANDLE = "@peme969";
const GOALS = [500, 1000, 2500, 5000, 10000, 25000, 50000, 100000, 250000, 500000, 1000000, 10000000, 100000000];
const SAMPLE = [{ date: new Date().toLocaleDateString("en-CA"), subscribers: 312, goal: 500, change: 4 }];

const SCREENS = {
  tv: "A TV shows the whole 2560 by 1440 image.",
  computer: "A computer shows a wide strip, 2560 by 423.",
  tablet: "A tablet shows the middle 1855 by 423.",
  phone: "A phone shows the middle 1546 by 423.",
};

const $ = (s) => document.querySelector(s);
const stage = $(".stage"), canvas = $("canvas"), ctx = canvas.getContext("2d");
const ice = $(".ice"), box = $("#count"), form = $(".controls"), say = $(".say");
const num = (n) => n.toLocaleString("en-US");
const goalFor = (n) => GOALS.find((g) => g > n) || GOALS.at(-1);
const day = (d, o) => new Intl.DateTimeFormat("en-US", { timeZone: "UTC", ...o }).format(new Date(`${d}T00:00:00Z`));

let art, today, shown;

/* ---------- drawing ---------- */

const picture = async (name) => { const i = new Image(); i.src = `/banner/${name}.webp`; await i.decode(); return i; };

async function loadArt() {
  const font = (family, file) => new FontFace(family, `url(/banner/${file}.woff2)`).load().then((f) => document.fonts.add(f));
  const [scene, iceLayer, icicles, badge, glow] = await Promise.all([
    ...["scene", "ice", "icicles", "badge"].map(picture),
    fetch("/banner/glow.bin").then((r) => { if (!r.ok) throw new Error("No artwork"); return r.arrayBuffer(); }),
    font("EverFrame Count", "count"), font("EverFrame Label", "label")]);
  const pixels = (img, x, y, w, h) => {
    const c = Object.assign(document.createElement("canvas"), { width: w, height: h }).getContext("2d");
    c.drawImage(img, -x, -y);
    return c.getImageData(0, 0, w, h);
  };
  const { x, y, w, h } = REGION, empty = pixels(scene, x, y, w, h);
  return { scene, icicles, badge, empty, bar: new ImageData(w, h), glow: readGlow(glow),
    ice: pixels(iceLayer, 0, 0, iceLayer.naturalWidth, iceLayer.naturalHeight).data };
}

function write(text, x, y, family, size, color, room, align = "left") {
  ctx.font = `${size}px "${family}"`;
  while (ctx.measureText(text).width > room) ctx.font = `${--size}px "${family}"`;
  ctx.fillStyle = color;
  ctx.textAlign = align;
  ctx.fillText(text, x, y);
  return ctx.measureText(text).width;
}

function draw({ count, goal, change, date, since }, fill = count / goal) {
  const LEFT = 692, RIGHT = 1868, label = "EverFrame Label";
  // Only this part of the picture ever changes.
  ctx.clearRect(640, 480, 1360, 460);
  ctx.drawImage(art.scene, 640, 480, 1360, 460, 640, 480, 1360, 460);
  pour(art.empty.data, art.bar.data, fill, art.ice, art.glow);
  ctx.putImageData(art.bar, REGION.x, REGION.y);
  ctx.drawImage(art.icicles, 1696, 701);
  ctx.drawImage(art.badge, RIGHT - art.badge.naturalWidth, 803);

  let room = RIGHT - LEFT;
  if (change != null) {
    const sign = change > 0 ? "+" : change < 0 ? "\u2212" : "";
    const color = change > 0 ? "#4ade80" : change < 0 ? "#ff6b6b" : "#c4d0dd";
    const when = !since || Date.parse(date) - Date.parse(since) === 864e5 ? "SINCE YESTERDAY" : `SINCE ${day(since, { month: "short", day: "numeric" })}`.toUpperCase();
    room -= 50 + Math.max(write(sign + num(Math.abs(change)), RIGHT, 592, label, 84, color, 300, "right"),
      write(when, RIGHT, 632, label, 29, "#c4d0dd", 300, "right"));
  }
  const pct = (Math.floor(Math.min(count / goal, 1) * 1000) / 10).toFixed(1);
  const progress = count < goal ? `SUBSCRIBERS  ·  ${pct}%` : count < GOALS.at(-1) ? `GOAL REACHED  ·  NEXT: ${num(goalFor(count))}` : "GOAL REACHED";
  write(`${num(count)} / ${num(goal)}`, LEFT, 626, "EverFrame Count", 132, "#f8fafc", room);
  write(progress, LEFT, 840, label, 37, "#e8eef4", 660);
  write(`${HANDLE}  ·  UPDATED DAILY  ·  ${day(date, { month: "short", day: "numeric", year: "numeric" })}`.replace(/·  \w+ \d+, \d+$/, (d) => d.toUpperCase()), LEFT, 888, label, 30, "#b0bdcb", 660);
}

/* ---------- controls ---------- */

function show(count, goal) {
  const before = today.change == null ? null : today.subscribers - today.change;
  shown = { count, goal, date: today.date, since: today.since, change: before == null ? null : count - before };
  draw(shown);
  ice.max = goal;
  ice.value = count;
  ice.setAttribute("aria-valuetext", `${num(count)} of ${num(goal)} subscribers`);
  if (document.activeElement !== box) box.value = count;
  canvas.setAttribute("aria-label", `EverFrame banner preview: ${num(count)} of ${num(goal)} subscribers`);
  $(".reset").disabled = count === today.subscribers && goal === today.goal;
}

function device(name) {
  stage.dataset.device = name;
  form.elements.device.value = name;
  say.textContent = SCREENS[name];
}

function poursIn() {
  const start = performance.now(), end = shown.count / shown.goal, was = shown;
  const step = (t) => {
    if (shown !== was) return; // someone is already using the controls
    const p = Math.min((t - start) / 1400, 1);
    draw(shown, end * (1 - (1 - p) ** 3));
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

/* ---------- the channel's own numbers ---------- */

function listUpdates(updates) {
  const cell = (tag, text, cls) => Object.assign(document.createElement(tag), { textContent: text, className: cls || "" });
  const row = (cells) => { const tr = document.createElement("tr"); tr.append(...cells); return tr; };
  const table = document.createElement("table"), head = document.createElement("thead"), body = document.createElement("tbody");
  head.append(row(["Update", "Subscribers", "Change"].map((t) => cell("th", t))));
  body.append(...updates.slice(0, 7).map((u) => row([
    cell("td", day(u.date, { month: "short", day: "numeric" })), cell("td", `${num(u.subscribers)} of ${num(u.goal)}`),
    cell("td", u.change == null ? "First update" : u.change ? `${u.change > 0 ? "+" : "\u2212"}${num(Math.abs(u.change))}` : "No change", u.change > 0 ? "up" : u.change < 0 ? "down" : "")])));
  table.append(head, body);
  $(".now").replaceChildren(table);
}

const latest = fetch("/api/status").then((r) => r.ok ? r.json() : Promise.reject()).then((d) => d.updates).catch(() => []);
latest.then((updates) => { if (updates.length) listUpdates(updates); });

try {
  let updates;
  [art, updates] = await Promise.all([loadArt(), latest]);
  [today] = updates.length ? updates : SAMPLE;
  if (!updates.length) $(".reset").textContent = "Show the sample";
  ctx.drawImage(art.scene, 0, 0, WIDTH, HEIGHT);
  show(today.subscribers, today.goal);
  device(matchMedia("(max-width: 45rem)").matches ? "phone" : "computer");
  ice.hidden = form.hidden = false;
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) poursIn();

  ice.addEventListener("input", () => show(Number(ice.value), Number(ice.max)));
  box.addEventListener("input", () => {
    const n = Math.floor(Number(box.value));
    if (box.value !== "" && n >= 0 && n <= GOALS.at(-1)) show(n, goalFor(n));
  });
  box.addEventListener("blur", () => { box.value = shown.count; });
  $(".reset").addEventListener("click", () => show(today.subscribers, today.goal));
  form.addEventListener("change", (e) => { if (e.target.name === "device") device(e.target.value); });
  form.addEventListener("submit", (e) => e.preventDefault());
} catch (e) {
  // The page still makes sense with a still picture.
  console.error(e);
  $(".world > img").src = "/img/sample-banner.webp";
  canvas.remove();
}

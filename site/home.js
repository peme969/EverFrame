// The live banner on the home page. It draws the same picture as draw.py.
import { FULL, HEIGHT, REGION, WIDTH, pour, readGlow, reveal } from "/pour.js";
import SETTINGS from "/settings.js";

const { handle: HANDLE, goals: GOALS, seasons: SEASONS, looks: LOOKS } = SETTINGS;
const SAMPLE = [{ date: new Date().toLocaleDateString("en-CA"), subscribers: 312, goal: 500, change: 4 }];

const SCREENS = {
  tv: "A TV shows the whole 2560 by 1440 image.",
  computer: "A computer shows a wide strip, 2560 by 423.",
  tablet: "A tablet shows the middle 1855 by 423.",
  phone: "A phone shows the middle 1546 by 423.",
};

const $ = (s) => document.querySelector(s);
const sky = $(".home-sky"), stage = $(".stage"), canvas = $("canvas"), ctx = canvas.getContext("2d");
const ice = $(".ice"), box = $("#count"), form = $(".controls"), say = $(".say");
const num = (n) => n.toLocaleString("en-US");
const goalFor = (n) => GOALS.find((g) => g > n) || GOALS.at(-1);
const day = (d, o) => new Intl.DateTimeFormat("en-US", { timeZone: "UTC", ...o }).format(new Date(`${d}T00:00:00Z`));

let art, today, shown, season;

/* ---------- drawing ---------- */

const picture = async (name) => { const i = new Image(); i.src = `/banner/${name}.webp`; await i.decode(); return i; };

function pixels(img, x, y, w, h) {
  const c = Object.assign(document.createElement("canvas"), { width: w, height: h }).getContext("2d");
  c.drawImage(img, -x, -y);
  return c.getImageData(0, 0, w, h);
}

const loadShared = async () => {
  const font = (family, file) => new FontFace(family, `url(/banner/${file}.woff2)`).load().then((f) => document.fonts.add(f));
  const [badge] = await Promise.all([picture("badge"), font("EverFrame Count", "count"), font("EverFrame Label", "label")]);
  return badge;
};
const shared = loadShared();

async function loadWinter() {
  const [scene, iceLayer, icicles, glow] = await Promise.all([
    ...["scene", "ice", "icicles"].map((n) => picture(`winter/${n}`)),
    fetch("/banner/winter/glow.bin").then((r) => { if (!r.ok) throw new Error("No artwork"); return r.arrayBuffer(); })]);
  const { x, y, w, h } = REGION, empty = pixels(scene, x, y, w, h), bar = new ImageData(w, h), light = readGlow(glow);
  const iceData = pixels(iceLayer, 0, 0, iceLayer.naturalWidth, iceLayer.naturalHeight).data;
  return { scene, paint(fraction) {
    pour(empty.data, bar.data, fraction, iceData, light);
    ctx.putImageData(bar, x, y);
    ctx.drawImage(icicles, 1696, 701);
  } };
}

async function loadSeason(name) {
  const [scene, full, seen] = await Promise.all(["scene", "full", "seen"].map((n) => picture(`${name}/${n}`)));
  const { x, y, w, h } = FULL, empty = pixels(scene, x, y, w, h), bar = new ImageData(w, h);
  const fullData = pixels(full, 0, 0, w, h).data, mask = pixels(seen, 0, 0, w, h).data.filter((_, i) => i % 4 === 0);
  return { scene, paint(fraction) {
    reveal(empty.data, fullData, mask, bar.data, fraction, LOOKS[name]);
    ctx.putImageData(bar, x, y);
  } };
}

const loaded = {};
const artFor = (name) => loaded[name] ??= Promise.all([name === "winter" ? loadWinter() : loadSeason(name), shared])
  .then(([own, badge]) => ({ ...own, badge }));

// Same rule as season_for in draw.py.
function seasonOn(date) {
  const starts = Object.entries(SEASONS).map(([name, start]) => [start, name]).sort();
  return (starts.filter(([start]) => start <= date.slice(5)).at(-1) || starts.at(-1))[1];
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
  ctx.drawImage(art.scene, 560, 480, 1440, 460, 560, 480, 1440, 460);
  art.paint(fill);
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
  write(`${HANDLE}  ·  UPDATED DAILY  ·  ${day(date, { month: "short", day: "numeric", year: "numeric" })}`.replace(/·  \w+ \d+, \d+$/, (d) => d.toUpperCase()), LEFT, 888, label, 30, `rgb(${LOOKS[season].small})`, 660);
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

function explain() {
  const start = day(`2001-${SEASONS[season]}`, { month: "long", day: "numeric" });
  say.textContent = `${SCREENS[stage.dataset.device]} The ${season} banner starts on ${start}.`;
}

function device(name) {
  stage.dataset.device = name;
  form.elements.device.value = name;
}

let asked;
async function wear(name) {
  asked = name;
  const next = await artFor(name);
  if (asked !== name) return; // another season was picked while this one loaded
  art = next;
  season = sky.dataset.season = name;
  form.elements.season.value = name;
  ctx.drawImage(art.scene, 0, 0, WIDTH, HEIGHT);
  if (shown) draw(shown);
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
  const now = new Intl.DateTimeFormat("en-CA", { timeZone: SETTINGS.timezone }).format();
  const [updates] = await Promise.all([latest, wear(seasonOn(now))]);
  [today] = updates.length ? updates : SAMPLE;
  if (!updates.length) $(".reset").textContent = "Show the sample";
  show(today.subscribers, today.goal);
  device(matchMedia("(max-width: 45rem)").matches ? "phone" : "computer");
  explain();
  ice.hidden = form.hidden = false;
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) poursIn();

  ice.addEventListener("input", () => show(Number(ice.value), Number(ice.max)));
  box.addEventListener("input", () => {
    const n = Math.floor(Number(box.value));
    if (box.value !== "" && n >= 0 && n <= GOALS.at(-1)) show(n, goalFor(n));
  });
  box.addEventListener("blur", () => { box.value = shown.count; });
  $(".reset").addEventListener("click", () => show(today.subscribers, today.goal));
  form.addEventListener("change", async (e) => {
    if (e.target.name === "device") device(e.target.value);
    if (e.target.name === "season") {
      try { await wear(e.target.value); } catch {
        delete loaded[e.target.value];
        form.elements.season.value = season;
        say.textContent = "That season did not load. Check your connection and pick it again.";
        return;
      }
    }
    explain();
  });
  form.addEventListener("submit", (e) => e.preventDefault());
} catch (e) {
  // The page still makes sense with a still picture.
  console.error(e);
  canvas.replaceWith(Object.assign(new Image(), { src: "/img/sample-banner.webp", alt: "Sample EverFrame banner" }));
}

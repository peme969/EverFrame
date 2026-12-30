"use strict";
const view = document.getElementById("view");
const SVG = "http://www.w3.org/2000/svg";
const TZ = "America/Chicago";
let visit = 0; // goes up on every page change, so late answers are dropped
let timer;

/* ---------- small helpers ---------- */

// Everything is added as text, never as HTML, because logs can contain anything.
function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat().filter((x) => x != null && x !== false));
  return el;
}
const NAMES = { passed: "Passed", failed: "Failed", running: "Running", skipped: "Skipped" };
function mark(kind, label = NAMES[kind]) {
  const s = document.createElementNS(SVG, "svg"), u = document.createElementNS(SVG, "use");
  s.setAttribute("class", `mark ${kind}`);
  if (label) { s.setAttribute("role", "img"); s.setAttribute("aria-label", label); } else s.setAttribute("aria-hidden", "true");
  u.setAttribute("href", `#${kind}`);
  s.append(u);
  return s;
}
const kindOf = (r) => r.status !== "completed" ? (r.status === "in_progress" ? "running" : "skipped")
  : r.conclusion === "success" ? "passed" : ["skipped", "cancelled", "neutral"].includes(r.conclusion) ? "skipped" : "failed";
const stateName = (r) => r.status !== "completed" ? (r.status === "in_progress" ? "Running" : "Waiting")
  : { success: "Passed", failure: "Failed", cancelled: "Cancelled", timed_out: "Timed out", skipped: "Skipped" }[r.conclusion] || "Failed";
const EVENTS = { schedule: "Schedule", workflow_dispatch: "Started by hand", push: "Push", pull_request: "Pull request" };

const fmt = (o) => new Intl.DateTimeFormat("en-US", { timeZone: TZ, ...o });
const when = (t) => fmt({ month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }).format(new Date(t));
const whenFull = (t) => fmt({ dateStyle: "medium", timeStyle: "long" }).format(new Date(t));
const dayName = (d) => new Intl.DateTimeFormat("en-US", { timeZone: "UTC", month: "short", day: "numeric" }).format(new Date(`${d}T00:00:00Z`));
const num = (n) => n.toLocaleString("en-US");
function ago(t) {
  const m = Math.round((Date.now() - Date.parse(t)) / 6e4);
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  if (m < 1440) return `${Math.round(m / 60)} hr ago`;
  const d = Math.round(m / 1440);
  return `${d} day${d === 1 ? "" : "s"} ago`;
}
function took(a, b) {
  if (!a) return "";
  const s = Math.max(0, Math.round((Date.parse(b || new Date()) - Date.parse(a)) / 1000));
  return s < 60 ? `${s}s` : s < 3600 ? `${Math.floor(s / 60)}m ${s % 60}s` : `${Math.floor(s / 3600)}h ${Math.floor((s % 3600) / 60)}m`;
}
const timeEl = (t) => h("time", { datetime: t, title: whenFull(t) }, ago(t));

async function load(path) {
  const r = await fetch(path);
  const data = await r.json().catch(() => ({}));
  if (r.status === 401) { location.href = "/admin"; return new Promise(() => {}); }
  if (!r.ok) throw new Error(data.error || "Could not load this. Try again in a minute.");
  return data;
}

/* ---------- overview ---------- */

function headline(d) {
  const { today, latest, runs } = d;
  if (runs[0] && runs[0].status !== "completed") return ["running", "A banner update is running", `It started ${ago(runs[0].started)}.`];
  if (today.state === "done") {
    const count = `${num(today.subscribers)} of ${num(today.goal)} subscribers`;
    if (latest?.report?.date === today.date && latest.report.live_check === false) return ["running", "Today’s banner was sent, but YouTube isn’t showing it yet", `${count}. YouTube can take a while to switch.`];
    return ["passed", "Today’s banner is up", `${count}.`];
  }
  if (runs[0] && kindOf(runs[0]) === "failed") return ["failed", "The last banner update failed", `${today.state === "due" ? "EverFrame tries again later today. " : ""}Open the run to see which step stopped.`];
  if (today.state === "due") return ["skipped", "Today’s banner hasn’t run yet", "GitHub often starts it hours after midnight Central. It gets five tries through the day."];
  return ["failed", "Today’s banner was missed", "Run it by hand from GitHub Actions with “Upload now” ticked."];
}

function checks(d) {
  const out = [], add = (kind, name, text) => out.push(h("li", {}, mark(kind), h("b", {}, name), h("span", {}, text)));
  const last = d.runs[0], rep = d.latest?.report, site = d.site.recent.find((r) => r.status === "completed");
  if (last) add(kindOf(last), "Last banner run", `${stateName(last)} ${ago(last.started)}`);
  else add("skipped", "Last banner run", "No runs yet");
  if (!rep) add("skipped", "Shown on YouTube", "Checked after the next update");
  else if (rep.live_check === true) add("passed", "Shown on YouTube", `Matched our image on ${dayName(rep.date)}`);
  else if (rep.live_check === false) add("failed", "Shown on YouTube", `Didn’t match our image on ${dayName(rep.date)}`);
  else add("skipped", "Shown on YouTube", rep.published ? "The check couldn’t finish" : "The update didn’t get that far");
  if (site) add(kindOf(site), "Website", `${kindOf(site) === "passed" ? "Up" : "Problem found"}, checked ${ago(site.started)}`);
  else add("skipped", "Website", "Waiting for the first check");
  add(d.schedule === "active" ? "passed" : "failed", "Daily schedule", d.schedule === "active" ? "On" : "Turned off in GitHub Actions");
  if (d.tokenExpires) {
    const days = Math.floor((Date.parse(d.tokenExpires.replace(" UTC", "Z").replace(" ", "T")) - Date.now()) / 864e5);
    if (Number.isFinite(days)) add(days < 14 ? "running" : "passed", "GitHub connection", `Token expires in ${days} day${days === 1 ? "" : "s"}`);
  } else add("passed", "GitHub connection", "Working");
  return h("ul", { class: "checks box" }, out);
}

function channelView(latest) {
  const rep = latest?.report, live = latest?.run.files["youtube-live.png"];
  if (!live) return h("div", { class: "channel" }, h("div", { class: "box empty" }, h("p", {}, "The channel view appears after the next banner update.")));
  return h("div", { class: "channel" },
    h("div", { class: "box" },
      h("img", { class: "strip", src: `/api/files/${live}`, alt: `Banner YouTube is serving: ${num(rep.subscribers)} of ${num(rep.goal)} subscribers` }),
      h("div", { class: "who" },
        rep.avatar && h("img", { class: "face", src: rep.avatar, alt: "", referrerpolicy: "no-referrer", onerror: (e) => e.target.remove() }),
        h("div", {}, h("b", {}, rep.channel_title || rep.handle), h("span", { class: "muted" }, `${rep.handle}, ${num(rep.subscribers)} subscribers`)),
        h("a", { class: "button", href: `https://www.youtube.com/${rep.handle}`, target: "_blank", rel: "noopener" }, "Open channel"))),
    h("p", { class: "cap" }, `This is the banner image YouTube sent back on ${when(rep.started_at)}, cropped the way it appears on a computer.`));
}

function renders(runs) {
  const list = runs.filter((r) => r.files["banner-full.png"]).slice(0, 14);
  const sec = h("section", {}, h("div", { class: "head" }, h("h2", {}, "Full banner images")));
  if (!list.length) { sec.append(h("p", { class: "box blank" }, "Each update will add its full 2560x1440 image here. The first one appears after the next run.")); return sec; }
  const img = h("img", { alt: "" }), save = h("a", { class: "button" }, "Download full image");
  const picks = list.map((r) => h("button", { class: "button", type: "button", onclick: () => pick(r) }, when(r.started)));
  function pick(r) {
    const src = `/api/files/${r.files["banner-full.png"]}`;
    img.src = src; img.alt = `Banner drawn on ${when(r.started)}`; save.href = `${src}?save`;
    picks.forEach((b, i) => b.setAttribute("aria-pressed", list[i] === r));
  }
  pick(list[0]);
  sec.firstChild.append(save);
  sec.append(h("div", { class: "box render" }, img), h("div", { class: "dates" }, picks), h("p", { class: "cap" }, "GitHub keeps these for 30 days."));
  return sec;
}

function uptime(d) {
  const counted = d.days.filter((x) => x.state === "done" || x.state === "missed");
  const done = counted.filter((x) => x.state === "done").length;
  const KIND = { done: "passed", missed: "failed", due: "", none: "" };
  const SAY = { done: "updated", missed: "missed", due: "not run yet", none: "before EverFrame started" };
  const total = d.site.passed + d.site.failed;
  const pct = total ? (Math.floor((d.site.passed / total) * 1000) / 10).toFixed(1).replace(/\.0$/, "") : null;
  const recent = d.site.recent.slice().reverse();
  const cells = (label, items) => h("div", { class: "cells", role: "img", "aria-label": label }, items);
  return h("section", {}, h("div", { class: "head" }, h("h2", {}, "Uptime")), h("div", { class: "ups" },
    h("div", { class: "box up" }, h("p", {}, h("strong", {}, counted.length ? `${done} of ${counted.length}` : "No"), `daily update${counted.length === 1 ? "" : "s"} made`),
      cells(`${done} of ${counted.length} days updated in the last 30 days`, d.days.map((x) => h("i", { class: KIND[x.state], title: `${dayName(x.date)}: ${SAY[x.state]}${x.subscribers != null ? `, ${num(x.subscribers)} subscribers` : ""}` }))),
      h("div", { class: "ends" }, h("span", {}, "30 days ago"), h("span", {}, "Today"))),
    h("div", { class: "box up" }, h("p", {}, h("strong", {}, pct ? `${pct}%` : "No checks yet"), pct ? "website uptime, last 30 days" : ""),
      cells(`Last ${recent.length} website checks, ${recent.filter((r) => kindOf(r) === "failed").length} failed`,
        recent.length ? recent.map((r) => h("i", { class: kindOf(r), title: `${when(r.started)}: ${stateName(r)}` })) : Array.from({ length: 48 }, () => h("i"))),
      h("div", { class: "ends" }, h("span", {}, recent.length ? when(recent[0].started) : "Checks run every 8 hours"), h("span", {}, "Latest check")))));
}

function growth(days) {
  const sec = h("section", {}, h("div", { class: "head" }, h("h2", {}, "Subscribers, last 30 days")));
  const points = days.map((d, i) => ({ ...d, i })).filter((d) => d.subscribers != null);
  if (points.length < 2) { sec.append(h("p", { class: "box blank" }, "The chart appears after two daily updates.")); return sec; }
  const W = 1000, H = 220, counts = points.map((p) => p.subscribers), low = Math.min(...counts), high = Math.max(...counts);
  // Round steps for about four grid lines.
  const raw = Math.max((high - low) / 3, 1), unit = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 5, 10].map((k) => k * unit).find((s) => s >= raw);
  const from = Math.max(0, Math.floor(low / step) * step - (low % step ? 0 : step)), to = Math.ceil(high / step) * step + (high % step ? 0 : step);
  const x = (i) => i / 29 * 100, y = (n) => (1 - (n - from) / (to - from)) * 100;
  const svg = (tag, props) => { const e = document.createElementNS(SVG, tag); for (const k in props) e.setAttribute(k, props[k]); return e; };
  const line = svg("svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", "aria-hidden": "true" });
  line.append(svg("polyline", { points: points.map((p) => `${x(p.i) / 100 * W},${y(p.subscribers) / 100 * H}`).join(" "), "vector-effect": "non-scaling-stroke" }));
  const place = (el, left, top) => { if (left != null) el.style.left = `${left}%`; if (top != null) el.style.top = `${top}%`; return el; };
  const grid = [];
  for (let n = from; n <= to; n += step) grid.push(place(h("span", { class: "grid" }, h("small", {}, num(n))), null, y(n)));
  const dots = points.map((p) => place(h("i"), x(p.i), y(p.subscribers)));
  const tip = h("div", { class: "tip", hidden: true }), cross = h("b", { hidden: true });
  const change = (k) => k ? points[k].subscribers - points[k - 1].subscribers : null;
  const signed = (n) => n == null ? "First update" : n ? `${n > 0 ? "+" : "\u2212"}${num(Math.abs(n))}` : "No change";
  const plot = h("div", { class: "plot", role: "img", "aria-label": `Subscribers went from ${num(counts[0])} on ${dayName(points[0].date)} to ${num(counts.at(-1))} on ${dayName(points.at(-1).date)}` }, grid, line, cross, dots, tip);
  plot.addEventListener("pointermove", (e) => {
    const r = plot.getBoundingClientRect(), at = (e.clientX - r.left) / r.width * 29;
    const k = points.reduce((best, p, j) => Math.abs(p.i - at) < Math.abs(points[best].i - at) ? j : best, 0), p = points[k];
    tip.replaceChildren(h("strong", {}, num(p.subscribers)), h("span", {}, `${dayName(p.date)}, ${signed(change(k)).toLowerCase()}`));
    tip.hidden = cross.hidden = false;
    place(cross, x(p.i)); place(tip, x(p.i), y(p.subscribers));
    tip.classList.toggle("left", p.i > 15);
  });
  plot.addEventListener("pointerleave", () => { tip.hidden = cross.hidden = true; });
  sec.append(h("div", { class: "box chart" }, plot, h("div", { class: "ends" }, h("span", {}, dayName(days[0].date)), h("span", {}, "Today")),
    h("details", {}, h("summary", {}, "Show as a table"), h("table", {}, h("tr", {}, ["Day", "Subscribers", "Change", "Goal"].map((t) => h("th", {}, t))),
      points.map((p, k) => h("tr", {}, [dayName(p.date), num(p.subscribers), signed(change(k)), num(p.goal)].map((t) => h("td", {}, t)))).reverse()))));
  return sec;
}

async function overviewPage() {
  const d = await load("/api/overview");
  const [kind, title, sub] = headline(d);
  if (d.runs[0] && d.runs[0].status !== "completed") again(15);
  return ["Overview", [
    h("div", { class: "title" }, mark(kind), h("div", {}, h("h1", {}, title), h("p", { class: "muted" }, sub))),
    h("div", { class: "duo" }, channelView(d.latest), checks(d)),
    growth(d.days), uptime(d), renders(d.runs),
    h("section", {}, h("div", { class: "head" }, h("h2", {}, "Latest runs"), h("a", { href: "/admin/runs", "data-nav": true }, "All runs")), runList(d.runs.slice(0, 5))),
  ]];
}

/* ---------- run history ---------- */

function runList(runs) {
  if (!runs.length) return h("p", { class: "box blank" }, "No runs to show.");
  return h("ul", { class: "runs box" }, runs.map((r) => h("li", {}, r.idle ? mark("skipped", "Nothing to do") : mark(kindOf(r), stateName(r)),
    h("div", {}, h("a", { href: `/admin/runs/${r.id}`, "data-nav": true }, r.title),
      r.files["banner-full.png"] && h("span", { class: "tag" }, "Has image"),
      r.idle && h("span", { class: "tag" }, "Banner was already up"),
      h("small", {}, `#${r.number}${r.attempt > 1 ? `, attempt ${r.attempt}` : ""}: ${EVENTS[r.event] || r.event}${r.event === "schedule" ? "" : ` (${r.actor})`} on ${r.branch}`)),
    timeEl(r.started), h("span", { class: "took" }, took(r.started, r.ended)))));
}

async function runsPage(which) {
  const q = new URLSearchParams(location.search), page = Number(q.get("page")) || 1, status = q.get("status") || "";
  const d = await load(`/api/runs?workflow=${which}&page=${page}&status=${status}`);
  if (d.runs.some((r) => r.status !== "completed")) again(15);
  const name = which === "site" ? "Website check" : "Daily banner";
  const to = (p, s) => { const u = new URLSearchParams(); if (p > 1) u.set("page", p); if (s) u.set("status", s); go(location.pathname + (u.size ? `?${u}` : "")); };
  return [name, [
    h("div", { class: "head" }, h("div", {}, h("h1", {}, name), h("p", { class: "muted" }, `${num(d.total)} run${d.total === 1 ? "" : "s"}`)),
      h("div", { class: "filter", role: "group", "aria-label": "Filter runs" }, [["", "All"], ["success", "Passed"], ["failure", "Failed"]].map(([v, t]) =>
        h("button", { class: "button", type: "button", "aria-pressed": String(status === v), onclick: () => to(1, v) }, t)))),
    runList(d.runs),
    d.pages > 1 && h("div", { class: "pager" }, h("button", { class: "button", disabled: page <= 1, onclick: () => to(page - 1, status) }, "Newer"),
      h("span", { class: "muted" }, `Page ${page} of ${d.pages}`), h("button", { class: "button", disabled: page >= d.pages, onclick: () => to(page + 1, status) }, "Older")),
  ]];
}

/* ---------- one run ---------- */

async function runPage(id) {
  const d = await load(`/api/runs/${id}`), r = d.run, f = r.files;
  const live = r.status !== "completed";
  if (live) again(8);
  const shot = (file, title) => f[file] && h("figure", { class: "box" }, h("a", { href: `/api/files/${f[file]}`, target: "_blank" }, h("img", { src: `/api/files/${f[file]}`, alt: title })),
    h("figcaption", {}, title, h("a", { href: `/api/files/${f[file]}?save` }, "Download")));
  const rep = d.report;
  return [`Run #${r.number}`, [
    h("p", {}, h("a", { href: r.file === "site-check.yml" ? "/admin/site" : "/admin/runs", "data-nav": true }, r.file === "site-check.yml" ? "Website check" : "Daily banner")),
    h("div", { class: "head" }, h("div", { class: "title" }, mark(kindOf(r), stateName(r)), h("div", {}, h("h1", {}, `${r.title} #${r.number}`),
      h("p", { class: "muted" }, rep?.failed_while ? `Stopped while ${rep.failed_while}` : `${stateName(r)}, started ${whenFull(r.started)}`))),
      h("a", { class: "button", href: r.url, target: "_blank", rel: "noopener" }, "Open on GitHub")),
    h("dl", { class: "facts box" }, [["Started by", r.event === "schedule" ? "Schedule" : `${EVENTS[r.event] || r.event} (${r.actor})`], ["Status", stateName(r)], ["Total time", took(r.started, r.ended)],
      rep?.subscribers != null ? ["Subscribers", `${num(rep.subscribers)} of ${num(rep.goal)}`] : ["Version", `${r.branch} ${r.sha}`]].map(([a, b]) => h("div", {}, h("dt", {}, a), h("dd", {}, b)))),
    (f["banner-full.png"] || f["youtube-live.png"]) && h("div", { class: "shots" }, shot("banner-full.png", "Full banner we drew"), shot("youtube-live.png", "Banner YouTube served afterwards")),
    d.jobs.map((j) => jobView(j, live)),
  ]];
}

function jobView(job, live) {
  const t0 = Date.parse(job.started), span = Math.max(1000, Date.parse(job.ended || new Date()) - t0);
  const body = h("div", {});
  const steps = job.steps.map((s) => {
    const bar = h("i");
    if (s.started && s.conclusion !== "skipped") {
      bar.style.setProperty("--from", `${Math.min(98, Math.max(0, (Date.parse(s.started) - t0) / span * 100))}%`);
      bar.style.setProperty("--span", `${Math.max(0, (Date.parse(s.ended || new Date()) - Date.parse(s.started)) / span * 100)}%`);
    } else bar.hidden = true;
    const log = h("div", { class: "log" }, h("div", { class: "ln" }, h("span"), h("span", { class: "tx muted" }, live ? "The log appears when the run finishes." : "Loading log…")));
    const el = h("details", { class: "step" }, h("summary", {}, mark(kindOf(s), stateName(s)), h("span", { class: "name" }, s.name), h("span", { class: "glass", "aria-hidden": "true" }, bar),
      h("span", { class: "took" }, s.conclusion === "skipped" ? "" : took(s.started, s.ended))), log);
    return { s, el, log };
  });
  const found = h("span", { class: "muted", "aria-live": "polite" });
  const toggle = (label, on, fn) => { const i = h("input", { type: "checkbox", onchange: () => fn(i.checked) }); i.checked = on; return h("label", {}, i, label); };
  let wait;
  const search = h("input", { type: "search", placeholder: "Search log", "aria-label": "Search log", oninput: () => { clearTimeout(wait); wait = setTimeout(() => find(search.value.trim()), 150); } });
  body.append(...steps.map((x) => x.el));
  const box = h("section", { class: "box job" }, h("div", { class: "tools" }, h("h2", {}, job.name), found, search,
    toggle("Times", false, (v) => body.classList.toggle("times", v)), toggle("Debug lines", true, (v) => body.classList.toggle("nodebug", !v)),
    !live && h("a", { href: `/api/jobs/${job.id}/log?raw` }, "Download log")), body);

  function find(q) {
    let hits = 0;
    for (const { el, log } of steps) {
      let here = 0;
      for (const ln of log.querySelectorAll(".ln")) {
        const tx = ln.querySelector(".tx"), hit = q && ln.dataset.t && ln.dataset.t.toLowerCase().includes(q.toLowerCase());
        if (ln.dataset.t != null) paint(tx, (ln.classList.contains("error") ? "Error: " : ln.classList.contains("warning") ? "Warning: " : "") + ln.dataset.t, hit ? q : "");
        ln.classList.toggle("nohit", Boolean(q) && !hit);
        if (hit) { here++; const g = ln.parentElement.closest(".log details"); if (g) { g.open = true; g.firstChild.classList.remove("nohit"); } }
      }
      if (q) el.open = here > 0;
      hits += here;
    }
    found.textContent = q ? `${num(hits)} match${hits === 1 ? "" : "es"}` : "";
    if (!q) openDefault();
  }
  function openDefault() {
    const bad = steps.find((x) => kindOf(x.s) === "failed"), main = steps.find((x) => /render/i.test(x.s.name)) || steps.find((x) => /open the public/i.test(x.s.name));
    for (const x of steps) x.el.open = x === (bad || main);
  }
  openDefault();
  if (!live) load(`/api/jobs/${job.id}/log`).then((d) => {
    for (const x of steps) fill(x.log, d.steps[x.s.number], x.s);
  }).catch((e) => { for (const x of steps) x.log.replaceChildren(h("div", { class: "ln" }, h("span"), h("span", { class: "tx" }, e.message))); });
  return box;
}

// Terminal colours, plus the search highlight.
function paint(el, raw, q) {
  el.replaceChildren();
  let color = "";
  for (const part of raw.split(/(\x1b?\[(?:\d{1,3}(?:;\d{1,3})*)?m)/)) {
    const code = part.match(/^\x1b?\[([\d;]*)m$/);
    if (code) { const c = code[1].split(";").find((x) => /^[39]\d$/.test(x)); color = c ? `c3${c[1]}` : ""; continue; }
    if (!part) continue;
    let rest = part;
    const into = color ? el.appendChild(h("span", { class: color })) : el;
    for (let i; q && (i = rest.toLowerCase().indexOf(q.toLowerCase())) >= 0; rest = rest.slice(i + q.length)) into.append(rest.slice(0, i), h("mark", {}, rest.slice(i, i + q.length)));
    into.append(rest);
  }
}

function fill(log, lines, step) {
  log.replaceChildren();
  if (!lines?.length) { log.append(h("div", { class: "ln" }, h("span"), h("span", { class: "tx muted" }, step.conclusion === "skipped" ? "This step was skipped." : "This step wrote nothing to the log."))); return; }
  let into = log, n = 0;
  for (const [t, line] of lines) {
    if (line.startsWith("##[endgroup]")) { into = log; continue; }
    const m = line.match(/^(?:##)?\[(group|error|warning|notice|debug|command)\](.*)$/), type = m?.[1] || "", said = m ? m[2] : line;
    const row = h(type === "group" ? "summary" : "div", { class: `ln ${type}`, "data-t": said }, h("span", { class: "no" }, String(++n)),
      h("span", {}, h("time", {}, t ? fmt({ hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" }).format(new Date(t)) : ""), h("span", { class: "tx" })));
    paint(row.querySelector(".tx"), (type === "error" ? "Error: " : type === "warning" ? "Warning: " : "") + said, "");
    if (type === "group") { into = h("details", {}, row); log.append(into); } else into.append(row);
  }
}

/* ---------- moving between pages ---------- */

const again = (seconds) => { const v = visit; clearTimeout(timer); timer = setTimeout(() => { if (v === visit) show(true); }, seconds * 1000); };

async function show(quiet) {
  const mine = ++visit, path = location.pathname.replace(/\/+$/, "");
  clearTimeout(timer);
  const run = path.match(/^\/admin\/runs\/(\d+)$/);
  const here = path === "/admin/site" ? path : path.startsWith("/admin/runs") ? "/admin/runs" : "/admin";
  for (const a of document.querySelectorAll("nav a")) a.toggleAttribute("aria-current", a.getAttribute("href") === here), a.hasAttribute("aria-current") && a.setAttribute("aria-current", "page");
  if (!quiet) view.replaceChildren(h("p", { class: "muted", role: "status" }, "Loading…"));
  try {
    const [title, parts] = await (run ? runPage(run[1]) : here === "/admin/site" ? runsPage("site") : here === "/admin/runs" ? runsPage("banner") : overviewPage());
    if (mine !== visit) return;
    document.title = `${title} | EverFrame admin`;
    view.replaceChildren(...parts.flat().filter(Boolean));
  } catch (e) {
    if (mine !== visit) return;
    view.replaceChildren(h("h1", {}, "This page couldn’t load"), h("p", { class: "notice", role: "alert" }, e.message), h("button", { class: "button", onclick: () => show() }, "Try again"));
  }
}
function go(to) { history.pushState(null, "", to); scrollTo(0, 0); show(); view.focus({ preventScroll: true }); }
document.addEventListener("click", (e) => {
  const a = e.target.closest("a[data-nav]");
  if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
  e.preventDefault();
  go(a.getAttribute("href"));
});
addEventListener("popstate", () => show());
show();

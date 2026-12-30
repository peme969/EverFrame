// The moving parts of everframe.peme969.dev: /api/status for the public home page,
// and the admin side, which is sign-in plus a read-only view of the GitHub Actions
// runs. It never writes to GitHub or YouTube.
import { splitLog } from "./log.js";

const COOKIE = "__Host-everframe";
const SESSION_DAYS = 7;
const BANNER = "daily-banner.yml";
const SITE = "site-check.yml";
// Central hour after which today counts as missed: the last scheduled try, plus GitHub's usual delay.
const LAST_TRY = 20;
const FILES = ["banner-full.png", "youtube-live.png", "report.json"];
const enc = new TextEncoder();

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";
    try {
      if (/^\/admin\/[\w-]+\.(css|js)$/.test(path)) return env.ASSETS.fetch(request);
      if (request.method === "POST") {
        // Only accept forms sent from this site.
        if (request.headers.get("Origin") !== url.origin) return text("Request refused.", 403);
        if (path === "/admin/login") return login(request, env, url);
        if (path === "/admin/logout") return redirect("/admin", cookie("", 0));
        return text("Not found", 404);
      }
      if (request.method !== "GET" && request.method !== "HEAD") return text("Not allowed", 405);

      if (path === "/api/status") return await publicStatus(env);

      const signedIn = await validSession(request, env);
      if (path.startsWith("/api/")) {
        if (!signedIn) return json({ error: "Your session ended. Sign in again.", code: "signed_out" }, 401);
        return await api(path, url, env);
      }
      return page(env, url, signedIn ? "/admin/app" : "/admin/signin", signedIn ? "" : notice(env, url));
    } catch (e) {
      if (e instanceof GitHubError) return json({ error: e.message, code: e.code }, 502);
      console.error(e);
      return path.startsWith("/api/")
        ? json({ error: "The dashboard hit an unexpected error. Try again in a minute." }, 500)
        : text("EverFrame admin hit an unexpected error. Try again in a minute.", 500);
    }
  },
};

/* ---------- sign-in ---------- */

const MIN_PASSWORD = 10;
const ready = (env) => (env.ADMIN_PASSWORD || "").length >= MIN_PASSWORD;

function notice(env, url) {
  if (!env.ADMIN_PASSWORD) return "Admin sign-in isn’t set up yet. Add an ADMIN_PASSWORD secret in Cloudflare.";
  if (!ready(env)) return `The ADMIN_PASSWORD secret is too short. Use at least ${MIN_PASSWORD} characters.`;
  return {
    wrong: "That password isn’t right. Try again.",
    slow: "Too many attempts. Wait a minute, then try again.",
  }[url.searchParams.get("e")] || "";
}

async function login(request, env, url) {
  if (!ready(env)) return redirect("/admin");
  const ip = request.headers.get("CF-Connecting-IP") || "local";
  const { success } = await env.LOGIN_LIMIT.limit({ key: ip });
  if (!success) return redirect("/admin?e=slow");
  const given = String((await request.formData()).get("password") || "");
  // Hash both first, so the comparison takes the same time whatever was typed.
  const [a, b] = await Promise.all([given, env.ADMIN_PASSWORD].map((v) => crypto.subtle.digest("SHA-256", enc.encode(v))));
  if (!crypto.subtle.timingSafeEqual(a, b)) return redirect("/admin?e=wrong");
  const expires = String(Date.now() + SESSION_DAYS * 864e5);
  return redirect("/admin", cookie(`${expires}.${await sign(expires, env)}`, SESSION_DAYS * 86400));
}

const cookie = (value, age) => `${COOKIE}=${value}; Path=/; Max-Age=${age}; Secure; HttpOnly; SameSite=Lax`;

// Changing either secret signs everyone out.
const sessionKey = (env) =>
  crypto.subtle.importKey("raw", enc.encode(`everframe\n${env.ADMIN_PASSWORD}\n${env.GITHUB_TOKEN || ""}`),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);

async function sign(value, env) {
  const mac = await crypto.subtle.sign("HMAC", await sessionKey(env), enc.encode(value));
  return [...new Uint8Array(mac)].map((x) => x.toString(16).padStart(2, "0")).join("");
}

async function validSession(request, env) {
  if (!ready(env)) return false;
  const found = (request.headers.get("Cookie") || "").match(/(?:^|;\s*)__Host-everframe=(\d{1,15})\.([0-9a-f]{64})(?:;|$)/);
  if (!found || Number(found[1]) < Date.now()) return false;
  const mac = Uint8Array.from(found[2].match(/../g), (h) => parseInt(h, 16));
  return crypto.subtle.verify("HMAC", await sessionKey(env), mac, enc.encode(found[1]));
}

/* ---------- public ---------- */

// What the banner says today and the updates before it. All of it is already
// public in history.json, and this needs no secret.
async function publicStatus(env) {
  const updates = (await readHistory(env)).slice(0, 30).map((h, i, all) => ({
    date: h.date, subscribers: h.subscribers, goal: h.goal,
    change: all[i + 1] ? h.subscribers - all[i + 1].subscribers : null,
    since: all[i + 1]?.date ?? null,
  }));
  return new Response(JSON.stringify({ updates }), {
    headers: { "Content-Type": "application/json", "Cache-Control": "public, max-age=300", "X-Content-Type-Options": "nosniff" },
  });
}

async function readHistory(env) {
  const r = await fetch(`${env.GITHUB_RAW || "https://raw.githubusercontent.com"}/${env.GITHUB_REPO}/main/history.json`,
    { cf: { cacheTtl: 300, cacheEverything: true } });
  if (!r.ok) throw new GitHubError("Could not read history.json from GitHub.", "github");
  return (await r.json()).sort((a, b) => b.date.localeCompare(a.date));
}

/* ---------- GitHub ---------- */

class GitHubError extends Error {
  constructor(message, code) { super(message); this.code = code; }
}

async function github(env, path) {
  if (!env.GITHUB_TOKEN) throw new GitHubError("Add a GITHUB_TOKEN secret in Cloudflare so the dashboard can read your runs.", "no_token");
  const base = env.GITHUB_API || "https://api.github.com";
  const ask = (address) => fetch(address, {
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "everframe-dashboard",
    },
    redirect: "manual",
  });
  let r = await ask(`${base}/repos/${env.GITHUB_REPO}${path}`);
  // GitHub points to the new address after the repository is renamed. Only follow it
  // on GitHub's API itself, because the request carries the token.
  const moved = [301, 307, 308].includes(r.status) && r.headers.get("Location");
  if (moved && moved.startsWith(`${base}/`)) r = await ask(moved);
  if (r.status === 401) throw new GitHubError("GitHub rejected the token. It may have expired. Create a new one and update GITHUB_TOKEN in Cloudflare.", "bad_token");
  if (r.status === 403 || r.status === 429) {
    throw r.headers.get("x-ratelimit-remaining") === "0"
      ? new GitHubError("GitHub’s hourly limit was reached. Try again later.", "limit")
      : new GitHubError("The GitHub token isn’t allowed to read this. Check that it has Actions: Read-only for this repository.", "forbidden");
  }
  if (r.status === 404 || r.status === 410) throw new GitHubError("GitHub no longer has this. Old logs and images are deleted after a while.", "gone");
  if (r.status >= 400) throw new GitHubError(`GitHub answered with an error (${r.status}). Try again in a minute.`, "github");
  return r;
}
const get = async (env, path) => (await github(env, path)).json();

// Logs and artifacts redirect to storage, which must not be sent our token.
async function download(env, path) {
  const r = await github(env, path);
  const to = r.headers.get("Location");
  if (!to) return r;
  const file = await fetch(to);
  if (!file.ok) throw new GitHubError("GitHub no longer has this file.", "gone");
  return file;
}

async function artifact(env, id) {
  const bytes = new Uint8Array(await (await download(env, `/actions/artifacts/${id}/zip`)).arrayBuffer());
  return bytes[0] === 0x50 && bytes[1] === 0x4b ? unzipFirst(bytes) : bytes;
}

// Artifacts are single files, but GitHub may still hand one over as a zip.
async function unzipFirst(b) {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  let end = b.length - 22;
  while (end > 0 && v.getUint32(end, true) !== 0x06054b50) end--;
  const dir = v.getUint32(end + 16, true);
  const method = v.getUint16(dir + 10, true), size = v.getUint32(dir + 20, true), at = v.getUint32(dir + 42, true);
  const start = at + 30 + v.getUint16(at + 26, true) + v.getUint16(at + 28, true);
  const data = b.subarray(start, start + size);
  if (method === 0) return data;
  return new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer());
}

/* ---------- data for the dashboard ---------- */

const runView = (r) => ({
  id: r.id, number: r.run_number, attempt: r.run_attempt, title: r.display_title, workflow: r.name,
  file: r.path.split("/").pop(), event: r.event, status: r.status, conclusion: r.conclusion,
  branch: r.head_branch, sha: r.head_sha.slice(0, 7), actor: r.triggering_actor?.login || r.actor?.login || "",
  started: r.run_started_at, ended: r.status === "completed" ? r.updated_at : null, url: r.html_url,
});

const centralNow = () => {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Chicago", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23",
  }).formatToParts(new Date()).map((x) => [x.type, x.value]));
  return { date: `${p.year}-${p.month}-${p.day}`, hour: Number(p.hour) };
};
// The schedule tries several times a day. Tries that found today's banner already up
// succeed without publishing a report.
const withFiles = (r, files = {}) => ({ ...runView(r), files,
  idle: r.event === "schedule" && r.conclusion === "success" && !files["report.json"] && Date.now() - Date.parse(r.run_started_at) < 29 * 864e5 });
const dayBefore = (d, n) => new Date(Date.parse(`${d}T00:00:00Z`) - n * 864e5).toISOString().slice(0, 10);

async function filesByRun(env) {
  const { artifacts } = await get(env, "/actions/artifacts?per_page=100");
  const runs = {};
  for (const a of artifacts) {
    if (a.expired || !FILES.includes(a.name)) continue;
    (runs[a.workflow_run?.id] ??= {})[a.name] ??= a.id;
  }
  return runs;
}

const readReport = async (env, files) => {
  if (!files?.["report.json"]) return null;
  try { return JSON.parse(new TextDecoder().decode(await artifact(env, files["report.json"]))); } catch { return null; }
};

async function overview(env) {
  const since = new Date(Date.now() - 30 * 864e5).toISOString().slice(0, 10);
  const first = await github(env, `/actions/workflows/${BANNER}/runs?per_page=100&branch=main`);
  const count = (s) => get(env, `/actions/workflows/${SITE}/runs?per_page=1&branch=main&status=${s}&created=%3E%3D${since}`).then((x) => x.total_count);
  // The website check is missing until its workflow is merged. Show that as "no checks yet".
  const site = async () => {
    const [recent, passed, failed] = await Promise.all([
      get(env, `/actions/workflows/${SITE}/runs?per_page=48&branch=main`), count("success"), count("failure")]);
    return { recent: recent.workflow_runs.map(runView), passed, failed };
  };
  const [runs, workflow, files, history, checks] = await Promise.all([
    first.json(),
    get(env, `/actions/workflows/${BANNER}`),
    filesByRun(env),
    readHistory(env),
    site().catch((e) => { if (e.code === "gone") return { recent: [], passed: 0, failed: 0 }; throw e; }),
  ]);

  const list = runs.workflow_runs.map((r) => withFiles(r, files[r.id])).filter((r) => !r.idle);
  const shown = list.find((r) => r.files["report.json"]);
  const now = centralNow();
  const done = Object.fromEntries(history.map((h) => [h.date, h]));
  const start = history.length ? history[history.length - 1].date : now.date;
  const days = [];
  for (let i = 29; i >= 0; i--) {
    const date = dayBefore(now.date, i);
    const state = done[date] ? "done" : date < start ? "none" : date === now.date && now.hour < LAST_TRY ? "due" : "missed";
    days.push({ date, state, subscribers: done[date]?.subscribers ?? null, goal: done[date]?.goal ?? null });
  }
  return json({
    today: days[29], days, runs: list, site: checks,
    latest: shown ? { run: shown, report: await readReport(env, shown.files) } : null,
    schedule: workflow.state,
    tokenExpires: first.headers.get("github-authentication-token-expiration"),
  });
}

async function api(path, url, env) {
  let m;
  if (path === "/api/overview") return overview(env);

  if (path === "/api/runs") {
    const file = url.searchParams.get("workflow") === "site" ? SITE : BANNER;
    const n = Math.min(Math.max(parseInt(url.searchParams.get("page"), 10) || 1, 1), 40);
    const status = url.searchParams.get("status");
    const filter = ["success", "failure"].includes(status) ? `&status=${status}` : "";
    const [data, files] = await Promise.all([
      get(env, `/actions/workflows/${file}/runs?per_page=25&page=${n}${filter}`).catch((e) => {
        if (e.code === "gone") return { total_count: 0, workflow_runs: [] };
        throw e;
      }),
      file === BANNER ? filesByRun(env) : {}]);
    return json({ total: data.total_count, page: n, pages: Math.min(Math.ceil(data.total_count / 25), 40),
      runs: data.workflow_runs.map((r) => file === BANNER ? withFiles(r, files[r.id]) : { ...runView(r), files: {} }) });
  }

  if ((m = path.match(/^\/api\/runs\/(\d+)$/))) {
    const [run, jobs, arts] = await Promise.all([
      get(env, `/actions/runs/${m[1]}`), get(env, `/actions/runs/${m[1]}/jobs`), get(env, `/actions/runs/${m[1]}/artifacts?per_page=100`)]);
    const files = {};
    for (const a of arts.artifacts) if (!a.expired && FILES.includes(a.name)) files[a.name] = a.id;
    return json({
      run: { ...runView(run), files },
      report: await readReport(env, files),
      jobs: jobs.jobs.map((j) => ({
        id: j.id, name: j.name, status: j.status, conclusion: j.conclusion, started: j.started_at, ended: j.completed_at,
        steps: (j.steps || []).map((s) => ({ number: s.number, name: s.name, status: s.status, conclusion: s.conclusion, started: s.started_at, ended: s.completed_at })),
      })),
    });
  }

  if ((m = path.match(/^\/api\/jobs\/(\d+)\/log$/))) {
    const [job, log] = await Promise.all([
      get(env, `/actions/jobs/${m[1]}`), download(env, `/actions/jobs/${m[1]}/logs`).then((r) => r.text())]);
    if (url.searchParams.has("raw")) {
      return new Response(log, { headers: { ...PRIVATE, "Content-Type": "text/plain; charset=utf-8", "Content-Disposition": `attachment; filename="everframe-log-${m[1]}.txt"` } });
    }
    return json({ steps: splitLog(log, job.steps || []) });
  }

  if ((m = path.match(/^\/api\/files\/(\d+)$/))) {
    const info = await get(env, `/actions/artifacts/${m[1]}`);
    if (!FILES.includes(info.name)) return text("Not found", 404);
    const type = info.name.endsWith(".png") ? "image/png" : "application/json";
    return new Response(await artifact(env, m[1]), { headers: { ...PRIVATE, "Cache-Control": "private, max-age=86400", "Content-Type": type,
      "Content-Disposition": `${url.searchParams.has("save") ? "attachment" : "inline"}; filename="everframe-${info.workflow_run?.id || ""}-${info.name}"` } });
  }
  return json({ error: "Not found" }, 404);
}

/* ---------- responses ---------- */

const PRIVATE = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "X-Robots-Tag": "noindex, nofollow" };
const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { ...PRIVATE, "Content-Type": "application/json" } });
const text = (body, status) => new Response(body, { status, headers: { ...PRIVATE, "Content-Type": "text/plain; charset=utf-8" } });
const redirect = (to, setCookie) => new Response(null, { status: 303, headers: { ...PRIVATE, Location: to, ...(setCookie && { "Set-Cookie": setCookie }) } });

async function page(env, url, file, message) {
  const html = await (await env.ASSETS.fetch(new URL(file, url))).text();
  return new Response(html.replace("<!--notice-->", message ? `<p class="notice" role="alert">${message}</p>` : ""), {
    headers: {
      ...PRIVATE,
      "Content-Type": "text/html; charset=utf-8",
      "Referrer-Policy": "same-origin",
      "Content-Security-Policy": "default-src 'self'; img-src 'self' https://yt3.ggpht.com https://yt3.googleusercontent.com; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    },
  });
}

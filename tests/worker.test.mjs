import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { splitLog } from "../src/log.js";
import worker from "../src/worker.js";

// Workers have this and Node doesn't.
crypto.subtle.timingSafeEqual ??= (a, b) => Buffer.from(a).equals(Buffer.from(b));

const HOST = "https://everframe.peme969.dev";
const HISTORY = [
  { date: "2026-12-29", subscribers: 143, goal: 500 },
  { date: "2026-12-30", subscribers: 144, goal: 500 },
];
const env = {
  ADMIN_PASSWORD: "correct horse", GITHUB_TOKEN: "token", GITHUB_REPO: "me/repo",
  LOGIN_LIMIT: { limit: async () => ({ success: true }) },
  ASSETS: { fetch: async (r) => new Response(`<p>${new URL(r.url || r).pathname}</p><!--notice-->`) },
};
let asked;
beforeEach(() => {
  asked = [];
  globalThis.fetch = async (url, init) => { asked.push([String(url), init]); return Response.json(HISTORY); };
});
const get = (path, headers) => worker.fetch(new Request(HOST + path, { headers }), env);
const signIn = (password, origin = HOST) => worker.fetch(new Request(`${HOST}/admin/login`, {
  method: "POST", headers: { Origin: origin }, body: new URLSearchParams({ password }) }), env);

test("anyone can read the status, newest first, without the GitHub token", async () => {
  const r = await get("/api/status");
  assert.equal(r.status, 200);
  assert.deepEqual((await r.json()).updates, [
    { date: "2026-12-30", subscribers: 144, goal: 500, change: 1, since: "2026-12-29" },
    { date: "2026-12-29", subscribers: 143, goal: 500, change: null, since: null }]);
  assert.equal(asked.length, 1);
  assert.ok(!JSON.stringify(asked).includes("token"));
});

test("everything else under /api needs a sign-in", async () => {
  for (const path of ["/api/overview", "/api/runs", "/api/runs/1", "/api/jobs/1/log", "/api/files/1", "/api/status/x"]) {
    assert.equal((await get(path)).status, 401, path);
  }
  assert.equal(asked.length, 0);
});

test("the right password opens the dashboard and a changed cookie does not", async () => {
  assert.match((await signIn("wrong password")).headers.get("Location"), /e=wrong/);
  const cookie = (await signIn("correct horse")).headers.get("Set-Cookie").split(";")[0];
  assert.match(await (await get("/admin", { Cookie: cookie })).text(), /admin\/app/);
  const last = cookie.at(-1) === "0" ? "1" : "0";
  assert.match(await (await get("/admin", { Cookie: cookie.slice(0, -1) + last })).text(), /signin/);
});

test("forms from other sites are refused", async () => {
  assert.equal((await signIn("correct horse", "https://evil.example")).status, 403);
});

test("a log is cut into its steps", () => {
  const steps = [{ number: 1, name: "Set up job" }, { number: 2, name: "Run it" }, { number: 3, name: "Complete job" }];
  const at = "2026-12-30T00:00:00.0000000Z";
  assert.deepEqual(Object.values(splitLog(`${at} hello\n${at} ##[group]Run it\n${at} Cleaning up orphan processes`, steps)).map((x) => x.length), [1, 1, 1]);
});

test("scheduled tries with nothing to do are marked, and left out of the overview", async () => {
  const run = (id, event) => ({ id, event, run_number: id, status: "completed", conclusion: "success", path: "x/daily-banner.yml",
    head_sha: "abcdefgh", run_started_at: new Date().toISOString(), updated_at: new Date().toISOString() });
  globalThis.fetch = async (url) => {
    if (url.includes("history.json")) return Response.json(HISTORY);
    if (url.includes("/artifacts?")) return Response.json({ artifacts: [{ id: 7, name: "banner-full.png", workflow_run: { id: 2 } }, { id: 8, name: "report.json", workflow_run: { id: 2 } }] });
    if (url.includes("/artifacts/8/zip")) return Response.json({ subscribers: 144 });
    if (url.includes("/runs?")) return Response.json({ total_count: 3, workflow_runs: [run(3, "schedule"), run(2, "schedule"), run(1, "workflow_dispatch")] });
    return Response.json({ state: "active" });
  };
  const Cookie = (await signIn("correct horse")).headers.get("Set-Cookie").split(";")[0];
  const all = await (await get("/api/runs", { Cookie })).json();
  assert.deepEqual(all.runs.map((r) => r.idle), [true, false, false]);
  const overview = await (await get("/api/overview", { Cookie })).json();
  assert.deepEqual(overview.runs.map((r) => r.id), [2, 1]);
  assert.equal(overview.latest.report.subscribers, 144);
});

test("the dashboard survives a renamed repository, and keeps the token on GitHub", async () => {
  let to = "https://api.github.com/repositories/1/actions/workflows/x";
  globalThis.fetch = async (url) => {
    asked.push(url);
    return url.includes("/repos/me/repo/") ? new Response("{}", { status: 301, headers: { Location: to } })
      : Response.json({ total_count: 0, workflow_runs: [], artifacts: [] });
  };
  const Cookie = (await signIn("correct horse")).headers.get("Set-Cookie").split(";")[0];
  assert.equal((await (await get("/api/runs", { Cookie })).json()).total, 0);
  to = "https://evil.example/";
  await get("/api/runs", { Cookie });
  assert.ok(!asked.some((u) => u.includes("evil")));
});

// GitHub gives one plain log per job. Cut it back into the steps of that job.
const LINE = /^\uFEFF?(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+Z) ?(.*)$/;

export function splitLog(log, steps) {
  const ran = steps.filter((s) => s.conclusion !== "skipped").sort((a, b) => a.number - b.number);
  const out = Object.fromEntries(ran.map((s) => [s.number, []]));
  if (!ran.length) return out;
  let at = 0, time = "";
  const isPost = (s) => s.name.startsWith("Post ");
  const isEnd = (s) => s.name === "Complete job";
  const next = (test) => {
    for (let i = at + 1; i < ran.length; i++) {
      if (!test(ran[i])) continue;
      // Actions can print a similar line themselves. Step times are whole seconds.
      if (ran[i].started_at && Date.parse(time) + 1000 < Date.parse(ran[i].started_at)) return;
      at = i;
      return;
    }
  };
  for (const raw of log.split(/\r?\n/)) {
    const m = raw.match(LINE);
    if (!m && !raw) continue;
    if (m) time = m[1];
    const line = m ? m[2] : raw;
    if (line.startsWith("##[group]Run ")) next((s) => !isPost(s) && !isEnd(s));
    else if (line === "Post job cleanup.") next(isPost);
    else if (line === "Cleaning up orphan processes") next(isEnd);
    out[ran[at].number].push([time, line]);
  }
  return out;
}

// Design: label verified Pixel HQ panes from one single-use request under
// the app home. The pure logic takes the mod API as an argument, so tests use
// a fake API and the mod never reads another mod's code.
// Implementation: claim the request with a conditional write, validate every
// row against live spaces and panes, merge names with a conditional write,
// publish, then replace the claim with a result.
// Example: herdr-team-labels-request.json {"id": "r1", "state": "pending",
// "rows": [{"space": "sp1", "tab": "tb1", "pane": "p1", "terminal": "t1",
// "role": "Lead"}]} becomes {"state": "applied", "reason": "ok", ...}.

export const REQUEST = "herdr-team-labels-request.json";
export const NAMES = "pixel-hq-names.json";
export const ROLES = ["Lead", "Coder", "Reviewer"];
export const ATTEMPTS = 3;

const FIELDS = ["space", "tab", "pane", "terminal", "role"];
const isMap = (value) => value !== null && typeof value === "object" && !Array.isArray(value);

// Design: reject the whole batch on the first problem with a fixed,
// secret-free code. Implementation: rows need all fields; each terminal and
// pane appears once; the space is local and holds the tab; the live pane is
// in that tab and shows that terminal. Example: validateRows([{...,
// role: "Boss"}], spaces, panes) returns "unknown-role".
export function validateRows(rows, spaces, panes) {
  if (!Array.isArray(rows) || rows.length === 0) return "invalid-request";
  if (!rows.every((row) => isMap(row) && FIELDS.every((key) => typeof row[key] === "string" && row[key] !== ""))) {
    return "invalid-request";
  }
  // One team lives in one space; a mixed batch is rejected as a unit.
  if (new Set(rows.map((row) => row.space)).size !== 1) return "unrelated-pane";
  const seen = new Set();
  for (const row of rows) {
    if (!ROLES.includes(row.role)) return "unknown-role";
    if (seen.has(`pane ${row.pane}`) || seen.has(`terminal ${row.terminal}`)) return "duplicate-row";
    seen.add(`pane ${row.pane}`).add(`terminal ${row.terminal}`);
    const space = spaces.find((item) => item?.id === row.space);
    if (!space || !(space.tabs ?? []).some((tab) => tab?.id === row.tab)) return "unrelated-pane";
    if (space.machine != null) return "remote-space";
    const pane = panes.find((item) => item?.pane === row.pane);
    if (pane && pane.tab !== row.tab) return "unrelated-pane";
    if (!pane || pane.terminal !== row.terminal) return "stale-mapping";
  }
  return null;
}

// Design: only an absent file means empty; saved entries win over live-only
// shared ones, and fields other than name and role are preserved.
// Implementation: raw null is absence; JSON that is not an object throws.
// Example: mergeNames('{"p1":{"color":"red"}}', {p8: {}}, rows) keeps color
// and p8 and sets p1's name and role.
export function mergeNames(raw, live, rows) {
  const saved = raw === null ? {} : JSON.parse(raw);
  if (!isMap(saved)) throw new Error("corrupt-names");
  const names = { ...saved };
  if (isMap(live)) for (const [pane, entry] of Object.entries(live)) if (!(pane in names)) names[pane] = entry;
  for (const row of rows) {
    names[row.pane] = { ...(isMap(names[row.pane]) ? names[row.pane] : {}), name: row.terminal, role: row.role };
  }
  return { names, text: `${JSON.stringify(names, null, 2)}\n` };
}

// Serialize with sorted keys so equal values compare equal in any key order,
// e.g. canonical({b: 1, a: 2}) === canonical({a: 2, b: 1}).
const canonical = (value) => JSON.stringify(value, (_key, item) => (isMap(item)
  ? Object.fromEntries(Object.entries(item).sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))) : item));

// Design: persist, then publish, revalidating on every stale write.
// Implementation: rows are validated before the names read and again after
// it, right before the conditional write, because panes can move while the
// read is awaited. Up to ATTEMPTS writes use the exact raw snapshot, and a
// failed or different shared readback is partial. Example: label(api, file,
// rows) returns {state: "applied", reason: "ok"}.
async function label(api, file, rows) {
  for (let attempt = 0; attempt < ATTEMPTS; attempt++) {
    let reason = validateRows(rows, api.spaces(), api.panes());
    if (reason) return { state: "rejected", reason };
    let raw;
    let merged;
    try {
      raw = await api.readTextFile(file);
      merged = mergeNames(raw, api.shared("pixel-hq.names"), rows);
    } catch {
      return { state: "rejected", reason: "corrupt-names" };
    }
    reason = validateRows(rows, api.spaces(), api.panes());
    if (reason) return { state: "rejected", reason };
    try {
      await api.writeTextFile(file, merged.text, raw);
    } catch {
      continue;
    }
    try {
      api.setShared("pixel-hq.names", merged.names);
    } catch {
      return { state: "partial", reason: "publish-failed" };
    }
    let published = false;
    try {
      published = canonical(api.shared("pixel-hq.names")) === canonical(merged.names);
    } catch {
      published = false;
    }
    return published ? { state: "applied", reason: "ok" } : { state: "partial", reason: "publish-uncertain" };
  }
  return { state: "rejected", reason: "names-write-failed" };
}

// Design: process the request once. A claimed request without a result is
// unresolved, and finished requests are never replayed. Implementation:
// claim and result use the exact previous raw text as the expected snapshot.
// Example: applyRequest(api) returns {state: "applied", id: "r1", reason: "ok"}.
export async function applyRequest(api) {
  const home = api.appHome();
  const file = `${home}/${REQUEST}`;
  const raw = await api.readTextFile(file);
  if (raw === null) return { state: "absent" };
  let request;
  try {
    request = JSON.parse(raw);
  } catch {
    return { state: "unresolved", reason: "invalid-request" };
  }
  if (!isMap(request)) return { state: "unresolved", reason: "invalid-request" };
  // A nonblank ID is required before any write, so every result is traceable.
  if (typeof request.id !== "string" || request.id.trim() === "") return { state: "unresolved", reason: "invalid-request" };
  if (request.state === "claimed") return { state: "unresolved", id: request.id };
  if (request.state !== "pending") return { state: "skipped", id: request.id };
  const claimed = `${JSON.stringify({ ...request, state: "claimed" }, null, 2)}\n`;
  try {
    await api.writeTextFile(file, claimed, raw);
  } catch {
    return { state: "lost", id: request.id };
  }
  const outcome = await label(api, `${home}/${NAMES}`, request.rows);
  const result = `${JSON.stringify({ ...request, state: outcome.state, reason: outcome.reason }, null, 2)}\n`;
  try {
    await api.writeTextFile(file, result, claimed);
  } catch {
    return { state: "unresolved", id: request.id };
  }
  return { state: outcome.state, id: request.id, reason: outcome.reason };
}

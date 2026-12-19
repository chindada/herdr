// Design: exercise the overlay's pure labeling logic with a fake mod API, so
// no window, app home or real names file is touched.
// Implementation: files live in a Map, writeTextFile rejects stale
// snapshots like the real API, and hooks inject races or failures.
// Example: node --test tests/test_herdr_team_labels.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { applyRequest, NAMES, REQUEST } from "../herdr-app/mods/herdr-team-labels/labels.js";

const REQ = `/app/${REQUEST}`;
const FILE = `/app/${NAMES}`;
const SPACES = [{ id: "sp1", machine: null, tabs: [{ id: "tb1" }, { id: "tb2" }] },
  { id: "sp2", machine: "vps", tabs: [{ id: "tb9" }] }, { id: "sp3", machine: null, tabs: [{ id: "tb3" }] }];
const PANES = [{ pane: "p1", tab: "tb1", terminal: "t1" }, { pane: "p2", tab: "tb1", terminal: "t2" },
  { pane: "p3", tab: "tb2", terminal: "t3" }, { pane: "p9", tab: "tb9", terminal: "t9" },
  { pane: "p5", tab: "tb3", terminal: "t5" }];
const ROWS = [{ space: "sp1", tab: "tb1", pane: "p1", terminal: "t1", role: "Lead" },
  { space: "sp1", tab: "tb1", pane: "p2", terminal: "t2", role: "Coder" }];

const request = (rows = ROWS, id = "r1") => JSON.stringify({ id, state: "pending", rows });

// Build a fake API, e.g. fakeApi({names: "{}", hooks: {failPublish: true}}).
// Hooks: onRead may remap panes during a read, failReadback makes the shared
// readback throw, and reorder publishes the same entries in another order.
function fakeApi({ names, live, panes = PANES, req = request(), hooks = {} } = {}) {
  const files = new Map();
  if (req !== null) files.set(REQ, req);
  if (names !== undefined) files.set(FILE, names);
  const log = [];
  let shared = live;
  let current = panes;
  let published = false;
  return {
    files, log,
    appHome: () => "/app",
    readTextFile: async (file) => {
      log.push(`read ${file}`);
      hooks.onRead?.(file, (next) => { current = next; });
      return files.get(file) ?? null;
    },
    writeTextFile: async (file, text, expected) => {
      log.push(`write ${file}`);
      hooks.beforeWrite?.(file, files);
      if ((files.get(file) ?? null) !== expected || hooks.failWrite?.(file, text)) throw new Error("stale snapshot");
      files.set(file, text);
      return null;
    },
    shared: (key) => {
      if (published && hooks.failReadback) throw new Error("readback failed");
      return key === "pixel-hq.names" ? shared : undefined;
    },
    setShared: (key, value) => {
      log.push(`setShared ${key}`);
      if (hooks.failPublish) throw new Error("publish failed");
      published = true;
      shared = hooks.mangle ? {} : hooks.reorder ? Object.fromEntries(Object.entries(value).reverse()) : value;
      return null;
    },
    spaces: () => SPACES,
    panes: () => current,
  };
}
const requestState = (api) => JSON.parse(api.files.get(REQ));
const savedNames = (api) => JSON.parse(api.files.get(FILE));

test("absent request does nothing", async () => {
  const api = fakeApi({ req: null });
  assert.deepEqual(await applyRequest(api), { state: "absent" });
  assert.deepEqual(api.log, [`read ${REQ}`]);
});

test("absent names start empty; corrupt names reject unchanged", async () => {
  const api = fakeApi();
  assert.equal((await applyRequest(api)).state, "applied");
  assert.deepEqual(savedNames(api), { p1: { name: "t1", role: "Lead" }, p2: { name: "t2", role: "Coder" } });
  for (const raw of ["{", "[]", "null"]) {
    const bad = fakeApi({ names: raw });
    assert.deepEqual(await applyRequest(bad), { state: "rejected", id: "r1", reason: "corrupt-names" });
    assert.equal(bad.files.get(FILE), raw);
    assert.equal(requestState(bad).reason, "corrupt-names");
  }
});

test("mixed saved and live entries are kept", async () => {
  const api = fakeApi({
    names: JSON.stringify({ p1: { name: "old", role: "Reviewer", color: "red" }, p7: { name: "saved" } }),
    live: { p7: { name: "live-p7" }, p8: { name: "live" } },
  });
  await applyRequest(api);
  assert.deepEqual(savedNames(api), { p1: { name: "t1", role: "Lead", color: "red" }, p7: { name: "saved" },
    p8: { name: "live" }, p2: { name: "t2", role: "Coder" } });
  assert.deepEqual(api.shared("pixel-hq.names"), savedNames(api));
});

test("repeated application is skipped without writes", async () => {
  const api = fakeApi();
  await applyRequest(api);
  const writes = api.log.length;
  assert.deepEqual(await applyRequest(api), { state: "skipped", id: "r1" });
  assert.equal(api.log.slice(writes).filter((entry) => entry.startsWith("write")).length, 0);
});

test("validation rejects the whole batch with a code", async () => {
  const cases = [
    ["stale-mapping", ROWS, [{ pane: "p1", tab: "tb1", terminal: "t5" }, { pane: "p4", tab: "tb1", terminal: "t1" }, ...PANES.slice(1)]],
    ["duplicate-row", [ROWS[0], { ...ROWS[0], role: "Coder" }], PANES],
    ["unknown-role", [{ ...ROWS[0], role: "Boss" }], PANES],
    ["remote-space", [{ space: "sp2", tab: "tb9", pane: "p9", terminal: "t9", role: "Coder" }], PANES],
    ["unrelated-pane", [{ space: "sp1", tab: "tb1", pane: "p3", terminal: "t3", role: "Coder" }], PANES],
    ["invalid-request", [], PANES],
    ["invalid-request", [{ space: "sp1" }], PANES],
    ["unrelated-pane", [ROWS[0], { space: "sp3", tab: "tb3", pane: "p5", terminal: "t5", role: "Coder" }], PANES],
  ];
  for (const [reason, rows, panes] of cases) {
    const api = fakeApi({ req: request(rows), panes });
    assert.deepEqual(await applyRequest(api), { state: "rejected", id: "r1", reason }, reason);
    assert.equal(api.files.has(FILE), false);
    assert.deepEqual(requestState(api), { id: "r1", state: "rejected", rows, reason });
  }
});

test("a missing or blank request ID changes nothing", async () => {
  for (const req of [JSON.stringify({ state: "pending", rows: ROWS }), request(ROWS, ""), request(ROWS, "  ")]) {
    const api = fakeApi({ req });
    assert.deepEqual(await applyRequest(api), { state: "unresolved", reason: "invalid-request" });
    assert.equal(api.log.some((entry) => entry.startsWith("write")), false);
  }
});

test("a pane remapped during the names read is rejected before writing", async () => {
  const remapped = [{ pane: "p1", tab: "tb1", terminal: "t2" }, { pane: "p2", tab: "tb1", terminal: "t1" }];
  const api = fakeApi({ live: { p7: {} }, hooks: { onRead: (file, setPanes) => file === FILE && setPanes(remapped) } });
  assert.deepEqual(await applyRequest(api), { state: "rejected", id: "r1", reason: "stale-mapping" });
  assert.equal(api.files.has(FILE), false);
  assert.deepEqual(api.shared("pixel-hq.names"), { p7: {} });
});

test("publication readback failure is partial; key order does not matter", async () => {
  const failing = fakeApi({ hooks: { failReadback: true } });
  assert.deepEqual(await applyRequest(failing), { state: "partial", id: "r1", reason: "publish-uncertain" });
  assert.equal(requestState(failing).state, "partial");
  const reordered = fakeApi({ hooks: { reorder: true } });
  assert.equal((await applyRequest(reordered)).state, "applied");
});

test("no other mod's code is read", async () => {
  const api = fakeApi();
  await applyRequest(api);
  assert.equal(api.log.some((entry) => entry.includes("/mods/")), false);
});

test("stale names writes retry, then give up after three attempts", async () => {
  let injected = false;
  const once = fakeApi({ hooks: { beforeWrite: (file, files) => {
    if (file === FILE && !injected) { injected = true; files.set(FILE, JSON.stringify({ p5: { name: "other" } })); }
  } } });
  assert.equal((await applyRequest(once)).state, "applied");
  assert.deepEqual(Object.keys(savedNames(once)).sort(), ["p1", "p2", "p5"]);
  let count = 0;
  const always = fakeApi({ hooks: { beforeWrite: (file, files) => {
    if (file === FILE) files.set(FILE, JSON.stringify({ [`p${++count + 10}`]: {} }));
  } } });
  assert.deepEqual(await applyRequest(always), { state: "rejected", id: "r1", reason: "names-write-failed" });
  assert.equal(always.log.filter((entry) => entry === `write ${FILE}`).length, 3);
});

test("failed or uncertain publication is partial and never replays", async () => {
  for (const [hooks, reason] of [[{ failPublish: true }, "publish-failed"], [{ mangle: true }, "publish-uncertain"]]) {
    const api = fakeApi({ hooks });
    assert.deepEqual(await applyRequest(api), { state: "partial", id: "r1", reason });
    assert.deepEqual(await applyRequest(api), { state: "skipped", id: "r1" });
  }
});

test("only one concurrent claim wins", async () => {
  const api = fakeApi();
  const states = (await Promise.all([applyRequest(api), applyRequest(api)])).map((result) => result.state).sort();
  assert.deepEqual(states, ["applied", "lost"]);
});

test("operations run in order", async () => {
  const api = fakeApi();
  await applyRequest(api);
  assert.deepEqual(api.log, [`read ${REQ}`, `write ${REQ}`, `read ${FILE}`, `write ${FILE}`,
    "setShared pixel-hq.names", `write ${REQ}`]);
});

test("a stranded claim stays unresolved", async () => {
  const api = fakeApi({ hooks: { failWrite: (file, text) => file === REQ && JSON.parse(text).state !== "claimed" } });
  assert.deepEqual(await applyRequest(api), { state: "unresolved", id: "r1" });
  assert.equal(requestState(api).state, "claimed");
  const writes = api.log.length;
  assert.deepEqual(await applyRequest(api), { state: "unresolved", id: "r1" });
  assert.equal(api.log.slice(writes).filter((entry) => entry.startsWith("write")).length, 0);
});

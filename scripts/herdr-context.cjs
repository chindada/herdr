#!/usr/bin/env node

const { execFileSync, spawnSync } = require("node:child_process");
const { createHash, randomUUID } = require("node:crypto");
const fs = require("node:fs");
const { isAbsolute, join } = require("node:path");

const pane = process.env.HC_TERMINAL_ID;
// A fixed root, so agent shells and hooks share notes even when TMPDIR differs.
const stateDir = join("/tmp", `herdr-context-${process.getuid()}`);
const maxNoteBytes = 2048;

// Design: notes belong to a checkout, which is the Git top-level directory
// (submodules and separate worktrees are their own checkouts) or, only when
// Git confirms there is no repository, the directory itself. Any other Git
// result, including a timeout, is an error so a note is never keyed against
// an unintended path.
// Implementation: run Git with an argument array under LC_ALL=C and inspect
// its status and stderr. Only the discovery failure "not a git repository
// (or any ...)" falls back to cwd. `checkout` is the canonical on-disk
// spelling (realpathSync.native); `legacy` is the spelling the previous
// helper stored (fs.realpathSync), still used as the key of pointerless sessions.
// Example: checkoutRoot("/repo/sub") -> { checkout: "/repo", legacy: "/repo" };
// on a case-insensitive disk, checkoutRoot("/tmp/plain dir") outside Git ->
// { checkout: "/private/tmp/Plain Dir", legacy: "/private/tmp/plain dir" }.
function checkoutRoot(cwd) {
  const git = spawnSync("git", ["-C", cwd, "rev-parse", "--show-toplevel"], {
    encoding: "utf8",
    timeout: 2000,
    env: { ...process.env, LC_ALL: "C" },
    stdio: ["ignore", "pipe", "pipe"],
  });
  let dir;
  if (git.error) {
    const why = git.error.code === "ETIMEDOUT" ? "timed out after 2 seconds" : git.error.message;
    throw new Error(`Git could not resolve the checkout of ${cwd}: ${why}.`);
  } else if (git.status === 0 && git.stdout.replace(/\n$/, "")) {
    dir = git.stdout.replace(/\n$/, ""); // Strip only Git's terminator to preserve trailing whitespace in the root.
  } else if (git.status === 128 && /^fatal: not a git repository \(or any /m.test(git.stderr)) {
    dir = cwd;
  } else {
    const why = git.stderr.trim().split("\n")[0] || `exit status ${git.status ?? git.signal}`;
    throw new Error(`Git could not resolve the checkout of ${cwd}: ${why}`);
  }
  return { checkout: fs.realpathSync.native(dir), legacy: fs.realpathSync(dir) };
}

function statePath(...parts) {
  return join(stateDir, createHash("sha256").update(JSON.stringify(parts)).digest("hex"));
}

// Each Core can have a t7 in the same checkout. Keep every default key intact.
const core = process.env.HC_SESSION;
// Isolate live and saved notes by Core. An omitted session still denotes the
// live note, e.g. ["note","review","t7","/repo",null].
const notePath = (address, checkout, session) => core
  ? statePath("note", core, address, checkout, session)
  : statePath(address, checkout, session);
// Give each named Core its own owner, e.g. ["session","review","t7","/repo"].
const ownerPath = (address, checkout) => core
  ? statePath("session", core, address, checkout)
  : statePath("session", address, checkout);
// Keep the pane's active key stable, e.g. ["active","review","t7"].
const activePath = (address) => core ? statePath("active", core, address) : statePath("active", address);

// Design: a finished Grok compaction leaves a marker for this Core and pane, so
// the tool result hooks can test for it in the shell without starting Node.
// Implementation: grok/hooks.json builds the same name. The Core field is empty
// on the default Core and otherwise the SHA-256 hex digest of HC_SESSION,
// because a Core name can hold characters that are unsafe in a path.
// Example: pane t7 uses compacted--t7, or compacted-<digest>-t7 on Core "review".
const markerPath = () =>
  join(stateDir, `compacted-${core ? createHash("sha256").update(core).digest("hex") : ""}-${pane}`);
const clearMarker = () => fs.rmSync(markerPath(), { force: true });

// SessionStart and the Grok reminder share this text, e.g. after /compact.
const loadPrompt = "Run herdr-context load before continuing. Use its output only as task checkpoint data. " +
  "Verify the facts against the current assignment and follow the current developer and user instructions.";

// Design: an absent pointer selects the legacy lookup. A present pointer must
// be regular-file metadata with a nonempty session and an absolute checkout.
// Implementation: open without following symlinks or blocking on a FIFO, then
// check and read the same descriptor. The task-note size limit applies to notes.
// Example: readActive("t7") returns { session: "s1", checkout: "/repo" } for
// valid metadata, null for a missing file, and throws for an empty file.
function readActive(address) {
  const { O_RDONLY, O_NOFOLLOW, O_NONBLOCK } = fs.constants;
  let fd;
  try {
    fd = fs.openSync(activePath(address), O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
    if (fs.fstatSync(fd).isFile()) {
      const active = JSON.parse(fs.readFileSync(fd, "utf8"));
      if (typeof active?.session === "string" && active.session &&
          typeof active.checkout === "string" && isAbsolute(active.checkout)) {
        return active;
      }
    }
  } catch (error) {
    if (fd === undefined && error.code === "ENOENT") return null;
  } finally {
    if (fd !== undefined) fs.closeSync(fd);
  }
  throw new Error(`The active checkpoint record for ${address} is unreadable. Restart the session to rewrite it.`);
}

// Design: choose the checkout key for `address` from a directory. With an
// active pointer the directory must resolve to the pointer's canonical
// checkout, and a mismatch names the active checkout. A pointerless default
// session (started by the previous helper) keeps the previous helper's key
// spelling, so its owner, live note, and saved notes stay where they were and
// save never accepts a session that load could not restore.
// A named Core needs both its pointer and its own matching owner. For example,
// an old review/t7 pointer alone cannot establish who wrote the shared note.
// Implementation: callers open the state directory first. Returns the
// checkout key, the pointer (or null), and the owner session ("" when none).
// Example: with pointer {session:"s1", checkout:"/a"},
// selectCheckout("t7", "/a/sub") -> { checkout: "/a", active, owner: "s1" };
// selectCheckout("t7", "/b") throws "The active checkout for t7 is /a, not /b. ...".
function selectCheckout(address, cwd) {
  const { checkout, legacy } = checkoutRoot(cwd);
  const active = readActive(address);
  if (!active && !core) return { checkout: legacy, active, owner: readNote(ownerPath(address, legacy)) };
  if (active && active.checkout !== checkout) {
    throw new Error(`The active checkout for ${address} is ${active.checkout}, not ${checkout}. ` +
      `Run herdr-context from ${active.checkout}.`);
  }
  const owner = readNote(ownerPath(address, checkout));
  if (core && (!active || active.session !== owner)) {
    throw new Error(`No matching checkpoint owner for ${address} on this Core. Start a fresh session with SessionStart enabled.`);
  }
  return { checkout, active, owner };
}

function openState(create) {
  if (create) {
    try {
      fs.mkdirSync(stateDir, { mode: 0o700 });
    } catch (error) {
      if (error.code !== "EEXIST") throw error;
    }
  }
  const info = fs.lstatSync(stateDir, { throwIfNoEntry: false });
  if (!info) return false;
  if (!info.isDirectory() || info.uid !== process.getuid() ||
      (info.mode & 0o077) !== 0) {
    throw new Error("The Herdr context directory must be private.");
  }
  return true;
}

function readNote(path) {
  const info = fs.lstatSync(path, { throwIfNoEntry: false });
  if (!info?.isFile() || info.size === 0 || info.size > maxNoteBytes) return "";
  return fs.readFileSync(path, "utf8");
}

function writeNote(path, text) {
  const draft = `${path}.${randomUUID()}`;
  fs.writeFileSync(draft, text, { flag: "wx", mode: 0o600 });
  try {
    fs.renameSync(draft, path);
  } finally {
    fs.rmSync(draft, { force: true });
  }
}

// The session whose saved note load may restore, e.g. "" when the pointer and
// the owner disagree.
const loadableSession = ({ active, owner }) => !active || active.session === owner ? owner : "";

// Design: replace this pane's live note for its checkout. A record from a
// directory outside the active checkout fails instead of writing a note that
// compaction would never save. After a Grok compaction, refuse to overwrite a
// saved note that was not loaded, and say so when no note could be loaded.
// Implementation: selectCheckout throws the mismatch before any write; the
// note is written privately and atomically by writeNote. Only a marked pane
// prints anything, so Codex and Claude Code records stay silent.
// Example: cd /repo && herdr-context record <<'EOF' ... EOF  (exit 0);
// from /other while /repo is active: exit 1, "The active checkout for t7 is /repo, ...".
function record() {
  const note = fs.readFileSync(0);
  if (note.length > maxNoteBytes || !note.toString("utf8").trim()) {
    throw new Error(`Send a nonempty task note of at most ${maxNoteBytes} bytes on stdin.`);
  }
  openState(true);
  const selected = selectCheckout(pane, process.cwd());
  const marked = fs.existsSync(markerPath());
  if (marked && readCheckpoint(selected.checkout, loadableSession(selected))) {
    throw new Error("This session was compacted. Run herdr-context load before recording a new note.");
  }
  writeNote(notePath(pane, selected.checkout), note);
  if (!marked) return;
  clearMarker();
  console.log("This conversation was compacted before this note, and no saved checkpoint could be loaded. " +
    "If you have not rebuilt the task from the durable team record yet, do that now and record again.");
}

// Design: read one hook payload and return null for any other event.
// Implementation: the session ID is always required. needsCwd is false for the
// Grok actions, which take the checkout from the active pointer.
// Example: hookEvent(["PostToolUse"], false) accepts an event without a cwd.
function hookEvent(names, needsCwd = true) {
  let event;
  try {
    event = JSON.parse(fs.readFileSync(0, "utf8"));
  } catch {
    throw new Error("The hook requires a JSON payload.");
  }
  if (!event || typeof event !== "object" || !names.includes(event.hook_event_name)) return null;
  if (typeof event.session_id !== "string" || !event.session_id ||
      (needsCwd && (typeof event.cwd !== "string" || !isAbsolute(event.cwd)))) {
    throw new Error("The hook requires a session ID and checkout.");
  }
  return event;
}

// PreCompact: save the note for this session, or block compaction without one.
// Design: keep the CLI-specific block response and the hook session check,
// and also require the hook's checkout and session to match the active
// pointer when one exists. A checkout mismatch or Git failure blocks with
// its own diagnosis instead of the missing-session advice.
// Implementation: selectCheckout errors land in the catch below; the saved
// note is written under the existing session-scoped key.
// Example: herdr-context save codex <<< '{"hook_event_name":"PreCompact",...,"cwd":"/other"}'
// prints {"continue":false,"stopReason":"The task checkpoint could not be saved: The active checkout ..."}.
function save(driver) {
  let reason;
  try {
    const event = hookEvent(["PreCompact"]);
    if (!event) return;
    const { checkout, active, owner } = openState(true) ? selectCheckout(pane, event.cwd) : {};
    if (owner !== event.session_id || (active && active.session !== event.session_id)) {
      reason = "No checkpoint session for this pane. Enable the SessionStart hook and restart the session.";
    } else {
      const current = readNote(notePath(pane, checkout));
      if (current) {
        writeNote(notePath(pane, checkout, event.session_id), current);
        return;
      }
      reason = "Record a task note with herdr-context record before compacting.";
    }
  } catch (error) {
    reason = `The task checkpoint could not be saved: ${error.message}`;
  }
  console.log(JSON.stringify(driver === "codex"
    ? { continue: false, stopReason: reason }
    : { decision: "block", reason }));
}

function readCheckpoint(checkout, session) {
  if (!session) return "";
  const saved = readNote(notePath(pane, checkout, session));
  return saved && saved === readNote(notePath(pane, checkout)) ? saved : "";
}

// SessionStart: reset the live note for a new session, or prompt a tool read.
// Design: a non-compaction start owns the pane for its launch checkout and
// records the active pointer; a compaction start prompts only when the
// pointer (if any), the owner, and the saved note all match this session.
// Implementation: the owner is written before the pointer, so an interrupted
// start leaves at most a pointerless (legacy) state or a stale pointer whose
// mismatch is reported, never a silently wrong note.
// Example: '{"hook_event_name":"SessionStart","session_id":"s1","cwd":"/repo","source":"startup"}'
// writes owner(t7, /repo) = s1 and active(t7) = {"session":"s1","checkout":"/repo"}.
function start() {
  const event = hookEvent(["SessionStart"]);
  if (!event) return;
  openState(true);
  if (event.source !== "compact") {
    const { checkout } = checkoutRoot(event.cwd);
    fs.rmSync(notePath(pane, checkout), { force: true });
    clearMarker();
    writeNote(ownerPath(pane, checkout), event.session_id);
    writeNote(activePath(pane), JSON.stringify({ session: event.session_id, checkout }));
    return;
  }
  const { checkout, active, owner } = selectCheckout(pane, event.cwd);
  if (owner !== event.session_id || (active && active.session !== event.session_id)) return;
  if (!readCheckpoint(checkout, event.session_id)) return;
  console.log(JSON.stringify({
    hookSpecificOutput: {
      hookEventName: "SessionStart",
      additionalContext: loadPrompt,
    },
  }));
}

// Design: accept a Grok event only from the session that owns this pane.
// Implementation: Grok sends subagentType and agent_type only from subagents.
// The pointer and its owner must both name the event's session, so a second
// session or a late event is ignored. The pointer also supplies the checkout.
// Example: with pointer {session: "s1", checkout: "/a"}, an event of s1 returns
// {session: "s1", checkout: "/a", name: "PostToolUse"} and one of s2 null.
function ownedEvent(names) {
  const event = hookEvent(names, false);
  if (!event || event.subagentType || event.agent_type || !openState(false)) return null;
  const active = readActive(pane);
  if (active?.session !== event.session_id ||
      readNote(ownerPath(pane, active.checkout)) !== active.session) return null;
  return { ...active, name: event.hook_event_name };
}

// PostCompact (Grok): save the live note again, then mark the compaction.
// Design: Grok's PreCompact cannot block, so a save that failed or timed out is
// repeated here while the note is still unchanged.
// Implementation: finally creates the marker even if this save fails too. An
// existing marker is simply written again. Example: after /compact in pane t7,
// compacted--t7 exists and load returns the newest note.
function compacted() {
  const active = ownedEvent(["PostCompact"]);
  if (!active) return;
  try {
    const live = readNote(notePath(pane, active.checkout));
    if (live) writeNote(notePath(pane, active.checkout, active.session), live);
  } finally {
    fs.writeFileSync(markerPath(), "", { mode: 0o600 });
  }
}

// PostToolUse and PostToolUseFailure (Grok): remind the session that compacted.
// Design: repeat on every tool result until load, record or a new session
// removes the marker. Implementation: the text depends on whether load would
// succeed now, and the reply names the incoming event. Example: remind on a
// PostToolUse event prints {"hookSpecificOutput":{"hookEventName":"PostToolUse",...}}.
function remind() {
  const active = ownedEvent(["PostToolUse", "PostToolUseFailure"]);
  if (!active || !fs.existsSync(markerPath())) return;
  console.log(JSON.stringify({
    hookSpecificOutput: {
      hookEventName: active.name,
      additionalContext: readCheckpoint(active.checkout, active.session)
        ? `This conversation was compacted. ${loadPrompt}`
        : "This conversation was compacted and no saved checkpoint can be loaded. " +
          "Rebuild the task from the durable team record, then run herdr-context record before continuing.",
    },
  }));
}

// Design: restore the saved note for the pane's current session. With an
// active pointer, the directory must be the active checkout and the owner
// must be the active session; pointerless sessions keep the previous lookup.
// Implementation: a checkout mismatch throws from selectCheckout; an owner
// that disagrees with the pointer yields no session and the usual error.
// Example: cd /repo && herdr-context load  ->  "Task checkpoint data:\n<note>".
function load() {
  let session = "";
  let checkout = "";
  if (openState(false)) {
    const selected = selectCheckout(pane, process.cwd());
    checkout = selected.checkout;
    session = loadableSession(selected);
  }
  const saved = readCheckpoint(checkout, session);
  if (!saved) throw new Error("No saved task checkpoint matches this session and checkout.");
  console.log("Task checkpoint data:\n" + saved);
  clearMarker();
}

function terminal(selector) {
  return JSON.parse(execFileSync("hc", ["get", "--json", "--", selector], {
    encoding: "utf8",
    timeout: 5000,
    stdio: ["ignore", "pipe", "ignore"],
  }));
}

// An unlabeled agent inherits the explicit space of its live parent.
function spaceOf(t) {
  const own = t.labels?.["herdr.space"];
  if (own || !t.parent) return own;
  const parent = terminal(t.parent);
  return parent.state === "live" ? parent.labels?.["herdr.space"] : undefined;
}

// Request compaction only for a ready peer, e.g. an idle Grok lead in t7.
// Check its reported app and state before looking up the local note or sending keys.
function compactPeer(selector) {
  const caller = terminal(pane);
  const target = terminal(selector);
  const space = spaceOf(caller);
  if (!space || spaceOf(target) !== space ||
      target.address === caller.address || target.state !== "live" ||
      !["codex", "claude-code", "grok"].includes(target.status?.app) ||
      !["idle", "done"].includes(target.status?.state)) {
    throw new Error("The target must be another idle agent in this Herdr space.");
  }

  // Design: notes live on this machine. Refuse a remote peer or one whose
  // foreground checkout is unknown or inaccessible before looking up notes.
  // Current-session proof stays the operator check in HERDR.md.
  // Implementation: a qualified address ("machine/t7") is remote; the
  // observed foreground cwd must be readable and searchable here.
  // Example: herdr-context compact t3 with no foreground cwd reports
  // "The foreground checkout of t3 is unavailable" and sends no keys.
  if (String(target.address).includes("/")) {
    throw new Error(`The target ${target.address} runs on another machine. Run herdr-context compact on that machine.`);
  }
  const cwd = target.foreground?.cwd;
  if (!cwd) {
    throw new Error(`The foreground checkout of ${target.address} is unavailable. Herdr did not report its working directory.`);
  }
  try {
    fs.accessSync(cwd, fs.constants.R_OK | fs.constants.X_OK);
  } catch (error) {
    throw new Error(`The checkout ${cwd} of ${target.address} is unavailable on this machine` +
      (error.code ? ` (${error.code}).` : "."));
  }
  const selected = openState(false) ? selectCheckout(target.address, cwd) : null;
  if (!selected || !readNote(notePath(target.address, selected.checkout))) {
    throw new Error("The target must record a task note before compaction.");
  }
  // Every peer needs the owner from SessionStart, even when its hook cannot block.
  if (!selected.owner) {
    throw new Error("The target has no checkpoint session. Enable its SessionStart hook and restart it.");
  }

  // Herdr holds keys until a person's typing has been quiet for 3 seconds.
  execFileSync("hc", ["keys", "--", target.address, ..."/compact", "enter"], {
    timeout: 15000,
    stdio: "ignore",
  });
}

const [action, ...args] = process.argv.slice(2);
try {
  if (action === "save" && args.length === 1 && ["claude", "codex"].includes(args[0])) {
    if (pane) save(args[0]);
  } else if (action === "start" && args.length === 0) {
    if (pane) start();
  } else if (action === "compacted" && args.length === 0) {
    if (pane) compacted();
  } else if (action === "remind" && args.length === 0) {
    if (pane) remind();
  } else if (pane && action === "record" && args.length === 0) {
    record();
  } else if (pane && action === "load" && args.length === 0) {
    load();
  } else if (pane && action === "compact" && args.length === 1 && args[0]) {
    compactPeer(args[0]);
  } else {
    throw new Error("In a Herdr pane, use herdr-context record, load, or compact <peer>.");
  }
} catch (error) {
  console.error(`herdr-context: ${error.message}`);
  process.exitCode = 1;
}

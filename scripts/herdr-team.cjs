#!/usr/bin/env node

// Design: verify a lead's local Herdr target before any launch, using only
// read-only hc and herdr-app queries. Exit 0 means verified, 1 not verified
// and 2 a usage error. Output never repeats raw child output.
// Implementation: every child runs from an argv array without a shell, and
// JSON answers are parsed before any comparison.
// Example: node scripts/herdr-team.cjs target --lead t1 --cli codex \
//   --checkout /srv/app --space sp1
"use strict";

const { spawnSync } = require("node:child_process");
const { randomUUID } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

class UsageError extends Error {}

// Design: accept only declared flags so unknown input is a usage error.
// Implementation: spec maps a flag to "value", "list" or "bool"; a value
// flag may appear once. Example: parseArgs(["--lead", "t1"], {"--lead":
// "value"}) returns {lead: "t1"}.
function parseArgs(argv, spec) {
  const opts = {};
  for (let i = 0; i < argv.length; i++) {
    const flag = argv[i];
    const kind = spec[flag];
    if (!kind) throw new UsageError(`Unsupported argument at position ${i + 1}.`);
    const key = flag.slice(2);
    if (kind === "bool") {
      opts[key] = true;
      continue;
    }
    if (i + 1 >= argv.length) throw new UsageError(`${flag} needs a value.`);
    const value = argv[++i];
    if (kind === "list") (opts[key] ??= []).push(value);
    else if (key in opts) throw new UsageError(`${flag} may appear once.`);
    else opts[key] = value;
  }
  return opts;
}

// Small predicates shared by the checks, e.g. isMap({}) is true and
// isText("") is false.
const isMap = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
const isText = (value) => typeof value === "string" && value !== "";

// Design: read one JSON answer from a read-only command. Implementation: a
// spawn error, nonzero exit or malformed JSON yields null, and stdout is
// never printed. Example: readJson("hc", ["server", "status", "--json"]).
function readJson(command, args) {
  const result = spawnSync(command, args, { encoding: "utf8", timeout: 10000, stdio: ["ignore", "pipe", "pipe"] });
  if (result.error || result.status !== 0) return null;
  try {
    return JSON.parse(result.stdout);
  } catch {
    return null;
  }
}

// Design: two spellings name the same physical directory only if device and
// inode match, so case variants and symlinks are judged by the filesystem.
// Implementation: any stat failure means different. Example:
// sameDir("/srv/app/", "/srv/link-to-app") is true.
function sameDir(a, b) {
  try {
    const x = fs.statSync(a);
    const y = fs.statSync(b);
    return x.isDirectory() && x.dev === y.dev && x.ino === y.ino;
  } catch {
    return false;
  }
}

// Design: compare the lead's foreground program with --cli. Grok needs two facts
// because its binary has a versioned name that other commands share, and a
// status alone is only what a program reports about itself.
// Implementation: return the first mismatch as a message, or "" when it fits.
// Example: cliMismatch({foreground: {name: "agent-host-2.0.31-macos-aarch64"},
// status: {app: "grok"}}, "grok") is "".
function cliMismatch(lead, cli) {
  const { name } = lead.foreground;
  const fits = cli === "grok" ? /^(grok|agent-host)(-|$)/.test(name) : name === cli;
  if (!fits) return `The lead's foreground CLI is ${name}, not ${cli}.`;
  const app = lead.status?.app;
  if (cli === "grok" && app !== "grok") return `The lead reports program ${isText(app) ? app : "none"}, not grok.`;
  return "";
}

// Design: check the spec's target rules with complete live evidence before
// any probe. Implementation: gather all four answers, reject incomplete
// evidence, then compare. Warnings never change the target. Example:
// verifyTarget({lead: "t1", cli: "codex", checkout: "/srv/app", space:
// "sp1"}) returns {ok, lines, facts}.
function verifyTarget(opts) {
  const errors = [];
  const fail = (message) => errors.push(`[Error] ${message}`);
  // The caller must be the expected lead before any terminal is looked up.
  if (process.env.HC_TERMINAL_ID !== opts.lead) {
    fail(`HC_TERMINAL_ID is ${process.env.HC_TERMINAL_ID || "unset"}, not the expected lead ${opts.lead}.`);
    return { ok: false, lines: errors };
  }
  const lead = readJson("hc", ["get", "--", opts.lead]);
  const server = readJson("hc", ["server", "status", "--json"]);
  const inventory = readJson("herdr-app", ["ls"]);
  const shown = readJson("herdr-app", ["status"]);
  const fg = lead?.foreground;
  if (!isMap(lead)) fail("hc get failed or printed malformed JSON.");
  else if (lead.state !== "live") fail(`The lead terminal is ${String(lead.state)}, not live.`);
  else if (!isMap(fg) || !isText(fg.name) || !isText(fg.cwd)) fail("hc get has no foreground name and folder for the lead.");
  if (!isText(server?.core?.id) || !isText(server?.core?.name)) fail("hc server status has no Core ID and name.");
  if (!Array.isArray(inventory?.spaces)) fail("herdr-app ls failed or printed malformed JSON.");
  if (!isText(shown?.space) || !isText(shown?.tab) || !isText(shown?.focused_pane)) {
    fail("herdr-app status lacks the displayed space, tab or focused pane.");
  }
  if (errors.length) return { ok: false, lines: errors };

  if (lead.address !== opts.lead) fail(`hc get returned address ${lead.address}, not the expected lead ${opts.lead}.`);
  if (!sameDir(opts.checkout, process.cwd()) || !sameDir(opts.checkout, fg.cwd)) {
    fail("The checkout, the current folder and the lead's foreground folder are not the same directory.");
  }
  const mismatch = cliMismatch(lead, opts.cli);
  if (mismatch) fail(mismatch);
  const labels = isMap(lead.labels) ? lead.labels : {};
  if (!("herdr.space" in labels)) fail("The lead has no herdr.space label; recheck after the layout settles.");
  else if (labels["herdr.space"] !== opts.space) fail(`The lead's herdr.space label is ${labels["herdr.space"]}, not ${opts.space}.`);
  const matches = inventory.spaces.filter((space) => space?.id === opts.space);
  const space = matches[0];
  let spot;
  if (matches.length !== 1) {
    fail(matches.length ? `herdr-app ls lists ${matches.length} spaces with ID ${opts.space}.`
      : `Space ${opts.space} is not in the active herdr-app inventory.`);
  } else {
    if (space.machine != null) fail(`Space ${opts.space} is on remote machine ${space.machine}; use the manual route.`);
    const spots = [];
    for (const tab of space.tabs ?? []) {
      for (const term of tab?.terminals ?? []) if (term?.terminal === opts.lead) spots.push({ tab: tab.id, pane: term.pane });
    }
    if (spots.length !== 1) fail(`The lead appears in ${spots.length} panes of space ${opts.space}.`);
    else if (!isText(spots[0].tab) || !isText(spots[0].pane)) fail("The lead's pane record lacks a tab or pane ID.");
    else spot = spots[0];
    if (spot && "herdr.tab" in labels && labels["herdr.tab"] !== spot.tab) {
      fail(`The lead's herdr.tab label is ${labels["herdr.tab"]}, but its pane is in tab ${spot.tab}.`);
    }
  }
  if (errors.length) return { ok: false, lines: errors };

  const checkout = fs.realpathSync.native(opts.checkout);
  const lines = [
    `[OK] Lead ${opts.lead} (parent ${lead.parent ?? "none"}) runs ${opts.cli === "grok" ? `grok (${fg.name})` : fg.name} in ${checkout}`,
    `[OK] Core ${server.core.name}/${server.core.id}`,
    `[OK] Space ${space.name} ${space.id} on this machine, tab ${spot.tab}, pane ${spot.pane}`,
    `[Note] The window shows space ${shown.space}, tab ${shown.tab}, focused pane ${shown.focused_pane}`,
  ];
  if (!sameDir(lead.cwd, checkout)) lines.push(`[Warn] The lead was launched in ${lead.cwd}, not the checkout.`);
  if (!sameDir(space.folder, checkout)) {
    lines.push(`[Warn] Space ${space.id} starts terminals in ${space.folder || "the home folder"}, not the checkout.`);
  }
  if (shown.space !== opts.space) lines.push(`[Warn] The window shows space ${shown.space}, not ${opts.space}.`);
  return { ok: true, lines, facts: { core: server.core, checkout } };
}

const TARGET_FLAGS = { "--lead": "value", "--cli": "value", "--checkout": "value", "--space": "value" };

// Design: reject incomplete target flags before any query. Example:
// checkTargetFlags({lead: "t1"}) throws a UsageError for --cli.
function checkTargetFlags(opts) {
  for (const key of ["lead", "cli", "checkout", "space"]) {
    if (!isText(opts[key])) throw new UsageError(`--${key} is required.`);
  }
  if (!["codex", "claude", "grok"].includes(opts.cli)) throw new UsageError("--cli must be codex, claude or grok.");
  if (!path.isAbsolute(opts.checkout)) throw new UsageError("--checkout must be an absolute path.");
}

const PREFLIGHT_FLAGS = {
  ...TARGET_FLAGS, "--source": "value", "--profile": "value", "--codex-profile": "value", "--codex-home": "value",
  "--settings": "value", "--path": "value", "--statusline-labels": "bool", "--pty": "bool", "--require": "list",
  "--require-env": "list", "--login-shell": "value",
};

// Design: only typed, nonsecret overrides exist, so arbitrary environment
// forwarding is a usage error. Example: --path "/opt/bin:/usr/bin" passes;
// --path rel/bin and --env A=b exit 2.
function checkPreflightFlags(opts) {
  checkTargetFlags(opts);
  const absolute = (value) => isText(value) && path.isAbsolute(value);
  if (!absolute(opts.source)) throw new UsageError("--source must be an absolute path.");
  if (!["codex", "claude", "claude-k"].includes(opts.profile)) throw new UsageError("--profile must be codex, claude or claude-k.");
  const codex = opts.profile === "codex";
  if ("codex-profile" in opts && (!codex || !/^[A-Za-z0-9_-]+$/.test(opts["codex-profile"]))) {
    throw new UsageError("--codex-profile needs --profile codex and a plain name.");
  }
  if ("codex-home" in opts && (!codex || !absolute(opts["codex-home"]))) throw new UsageError("--codex-home needs --profile codex and an absolute path.");
  if ("settings" in opts && (codex || !absolute(opts.settings))) throw new UsageError("--settings needs a Claude profile and an absolute path.");
  if ("login-shell" in opts && !absolute(opts["login-shell"])) throw new UsageError("--login-shell must be an absolute path.");
  if ("path" in opts && !opts.path.split(":").every(absolute)) throw new UsageError("--path entries must be absolute.");
  for (const tool of opts.require ?? []) {
    if (!/^[A-Za-z0-9_.+][A-Za-z0-9_.+-]*$/.test(tool) && !absolute(tool)) throw new UsageError("--require needs a command name or absolute path.");
  }
  for (const name of opts["require-env"] ?? []) {
    if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(name)) throw new UsageError("--require-env needs a variable name.");
  }
}

// Design: read an optional JSON file where only absence means none.
// Implementation: ENOENT returns undefined; other errors and bad JSON throw.
// Example: readJsonFile("/x/.mcp.json") is undefined when the file is absent.
function readJsonFile(file) {
  let text;
  try {
    text = fs.readFileSync(file, "utf8");
  } catch (error) {
    if (error.code === "ENOENT") return undefined;
    throw error;
  }
  return JSON.parse(text);
}

// Design: collect executables and required `${NAME}` exports from a server
// map without starting servers. Implementation: every entry must be a map;
// LSP and stdio MCP entries need a nonblank command. Claude supplies
// CLAUDE_PLUGIN_* itself, so ${CLAUDE_PLUGIN_ROOT} resolves to the plugin
// and those names are not required. Example: serverRequirements({a:
// {command: "npx", env: {K: "${API_KEY}"}}}, true) returns {commands:
// ["npx"], names: ["API_KEY"]}.
function serverRequirements(servers, stdioOnly, root) {
  if (!isMap(servers)) throw new Error("Malformed server map");
  const commands = [];
  const names = [];
  for (const server of Object.values(servers)) {
    if (!isMap(server)) throw new Error("Malformed server");
    const text = JSON.stringify([server.command, server.args, server.env, server.url, server.headers]);
    for (const match of text.matchAll(/\$\{([A-Za-z_][A-Za-z0-9_]*)\}/g)) {
      if (!match[1].startsWith("CLAUDE_PLUGIN_")) names.push(match[1]);
    }
    if (stdioOnly && server.type !== undefined && server.type !== "stdio") continue;
    if (!isText(server.command) || !server.command.trim()) throw new Error("Server without a command");
    commands.push(root ? server.command.replaceAll("${CLAUDE_PLUGIN_ROOT}", root) : server.command);
  }
  return { commands, names };
}

// Design: merge one kind of plugin server in Claude Code's load order, so a
// replaced definition is neither validated nor required. Implementation: the
// optional root file comes first, then each declared map or path in order, and
// a later name wins. A declared file must exist; an https:// MCP bundle has no
// local file to read. Example: pluginServers("/p", "mcpServers", ".mcp.json",
// [{y: {command: "npx"}}]) returns that y even if /p/.mcp.json defines one too.
function pluginServers(installPath, field, rootFile, declared) {
  // Remove the outer key of a wrapped file, e.g. {mcpServers: {y: {...}}} gives
  // {y: {...}}. In an MCP file that key is always the wrapper, so {mcpServers:
  // {command: "npx"}} has no server name and is rejected later. An LSP file can
  // also use the key as a server name. A string command marks that server, e.g.
  // {lspServers: {command: "npx"}}; a wrapped server named command is an object.
  const unwrap = (servers) => {
    const value = servers?.[field];
    const bareServer = field === "lspServers" && isText(value?.command);
    return isMap(value) && !bareServer ? value : servers;
  };
  const root = readJsonFile(path.join(installPath, rootFile));
  const maps = root === undefined ? [] : [unwrap(root)];
  // flat() turns a single entry or an array into one list, but a nested array
  // stays an array and is rejected below, e.g. [[{x: {...}}]].
  for (const entry of declared === undefined ? [] : [declared].flat()) {
    if (field === "mcpServers" && isText(entry) && entry.startsWith("https://")) continue;
    maps.push(isText(entry) ? unwrap(readJsonFile(path.resolve(installPath, entry))) : entry);
  }
  if (!maps.every(isMap)) throw new Error("Missing or malformed server map");
  return Object.assign({}, ...maps);
}

// Design: list one installed Claude plugin's effective LSP and MCP
// requirements. Implementation: merge each kind on its own, so an LSP and an
// MCP server may share a name, then check each merged map once. Example:
// pluginRequirements("/p") returns {commands: ["pyright-langserver"],
// names: []} for a pyright plugin.
function pluginRequirements(installPath) {
  const manifest = readJsonFile(path.join(installPath, ".claude-plugin/plugin.json")) ?? {};
  if (!isMap(manifest)) throw new Error("Malformed plugin manifest");
  const lsp = pluginServers(installPath, "lspServers", ".lsp.json", manifest.lspServers);
  const mcp = pluginServers(installPath, "mcpServers", ".mcp.json", manifest.mcpServers);
  const sets = [serverRequirements(lsp, false, installPath), serverRequirements(mcp, true, installPath)];
  return { commands: sets.flatMap((set) => set.commands), names: sets.flatMap((set) => set.names) };
}

// Design: find a Python 3.11+ for the Codex parser the way check-env.zsh
// does: uv's offline interpreter first, then python3. Example: returns
// "/opt/homebrew/bin/python3.14" or "python3".
function codexPython() {
  const found = spawnSync("uv", ["python", "find", ">=3.11", "--offline", "--no-python-downloads", "--no-cache",
    "--no-project", "--no-config"], { encoding: "utf8", timeout: 10000, stdio: ["ignore", "pipe", "ignore"] });
  const interpreter = found.status === 0 ? found.stdout.trim() : "";
  return interpreter && path.isAbsolute(interpreter) ? interpreter : "python3";
}

// Design: decide every executable the profile needs from its effective
// settings. Implementation: Codex uses the shared parser's --commands mode;
// Claude reads .claude.json, then enabled plugins from settings.json with
// --settings overriding each key. Example: requiredTools({profile: "codex"},
// home) returns {tools: ["codex", "npx"]}.
function requiredTools(opts, home) {
  const tools = [...(opts.require ?? [])];
  const names = [...(opts["require-env"] ?? [])];
  if (opts.profile === "codex") {
    const dir = opts["codex-home"] ?? `${home}/.codex`;
    const files = [`${dir}/config.toml`, ...(opts["codex-profile"] ? [`${dir}/${opts["codex-profile"]}.config.toml`] : [])];
    const parsed = spawnSync(codexPython(), ["-IB", `${opts.source}/scripts/check-codex-config.py`, "--commands", ...files],
      { encoding: "utf8", timeout: 10000, stdio: ["ignore", "pipe", "ignore"] });
    if (parsed.status === 3) return { error: "The Codex parser needs Python 3.11 or later with tomllib." };
    if (parsed.status !== 0) return { error: "Could not read the effective Codex MCP servers and plugins." };
    tools.push("codex", ...parsed.stdout.split("\n").filter(Boolean));
  } else {
    const dir = `${home}/.${opts.profile}`;
    tools.push(`${home}/.local/bin/claude`);
    let settings;
    let extra;
    let installed;
    try {
      const user = readJsonFile(`${dir}/.claude.json`);
      if (user !== undefined && !isMap(user)) throw new Error("Malformed .claude.json");
      if (user !== undefined && "mcpServers" in user) {
        const found = serverRequirements(user.mcpServers, true);
        tools.push(...found.commands);
        names.push(...found.names);
      }
      settings = readJsonFile(`${dir}/settings.json`) ?? {};
      extra = opts.settings ? readJsonFile(opts.settings) : {};
      installed = readJsonFile(`${dir}/plugins/installed_plugins.json`) ?? {};
      if (!isMap(settings) || !isMap(extra) || !isMap(installed)) throw new Error("Malformed settings");
    } catch {
      return { error: "Could not read the Claude settings, user MCP servers or installed plugins." };
    }
    const enabled = { ...(isMap(settings.enabledPlugins) ? settings.enabledPlugins : {}),
      ...(isMap(extra.enabledPlugins) ? extra.enabledPlugins : {}) };
    for (const [key, on] of Object.entries(enabled)) {
      if (on !== true) continue;
      const entries = installed.plugins?.[key];
      const entry = Array.isArray(entries) ? entries.find((item) => item?.scope === "user") : undefined;
      if (!isText(entry?.installPath)) return { error: `Could not find the user installation of plugin ${key}.` };
      try {
        const found = pluginRequirements(entry.installPath);
        tools.push(...found.commands);
        names.push(...found.names);
      } catch {
        return { error: `Could not read valid MCP or LSP servers of plugin ${key}.` };
      }
    }
  }
  return { tools: [...new Set(tools)].sort(), names: [...new Set(names)].sort() };
}

// Design: one fixed probe reports only facts, never values of credentials.
// Implementation: data arrives as positional arguments after $0; each line
// starts with "herdr-probe". Example: herdr-probe tool dart=/opt/bin/dart.
const PROBE_SH = [
  "source=$1; shift",
  'printf "herdr-probe cwd=%s\\n" "$(pwd -P)"',
  'printf "herdr-probe uid=%s\\n" "$(id -u)"',
  "if [ -t 0 ] && [ -t 1 ]; then tty=yes; else tty=no; fi",
  'printf "herdr-probe tty=%s\\n" "$tty"',
  "helper=$HOME/.local/bin/herdr-context",
  'if [ ! -f "$helper" ] || [ ! -x "$helper" ]; then state=absent',
  'elif ! cmp -s "$source" "$helper"; then state=stale',
  'elif ! found=$(command -v herdr-context) || [ ! "$found" -ef "$helper" ]; then state=shadowed',
  "else state=ok; fi",
  'printf "herdr-probe helper=%s\\n" "$state"',
  'printf "herdr-probe codex_home=%s\\n" "${CODEX_HOME-unset}"',
  'printf "herdr-probe claude_config_dir=%s\\n" "${CLAUDE_CONFIG_DIR-unset}"',
  'printf "herdr-probe labels=%s\\n" "${HERDR_STATUSLINE_LABELS-unset}"',
  'while [ "$#" -gt 0 ] && [ "$1" != -- ]; do',
  '  if found=$(command -v "$1"); then printf "herdr-probe tool %s=%s\\n" "$1" "$found";',
  '  else printf "herdr-probe tool %s=missing\\n" "$1"; fi',
  "  shift",
  "done",
  '[ "$#" -gt 0 ] && shift',
  "for name do",
  '  if awk -v n="$name" "BEGIN { exit(length(ENVIRON[n]) == 0) }" </dev/null; then',
  '    printf "herdr-probe env %s=set\\n" "$name"; else printf "herdr-probe env %s=unset\\n" "$name"; fi',
  "done",
].join("\n");
const LOGIN_CODE = 'exec "$@"';
// Checker notes that mean a parser was skipped, with the fact we report.
const SKIPPED = [["JSON and MCP credential checks require jq.", "the checker skipped Claude JSON checks: jq is missing"],
  ["Skipped TOML and MCP credential checks", "the checker skipped Codex TOML checks: Python 3.11+ is missing"]];
const PUBLIC_ONLY = "[Note] CONTEXT7_API_KEY is unset or empty. Context7 access is public-only.";
// Frame our command's output after any login startup output: a leading
// newline ends unterminated startup bytes, and the nonce ($0) cannot be
// guessed by startup files. Example output: "\nN begin\n...\nN end 0\n".
const FRAME_SH = 'printf "\\n%s begin\\n" "$0"; "$@"; status=$?; printf "\\n%s end %s\\n" "$0" "$status"; exit "$status"';
// CSI, OSC (BEL or ST), DCS and other two-byte escape sequences.
const ESCAPES = /\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|P[^\x1b]*\x1b\\|[@-Z\\-_])/g;

// Design: run checker or probe argv through hc on one route and keep only
// the framed lines it printed. Implementation: overrides follow the login
// sentinel as `env K=V`, so startup files cannot replace them; escapes and
// CR are removed before exact matching; text outside the frame is ignored.
// Example: probeCall(ctx, "login", "run", argv) returns {status, lines,
// timeout} where lines are only the command's own output.
function probeCall(ctx, route, kind, argv) {
  const nonce = `herdr-frame-${randomUUID()}`;
  const command = ["/usr/bin/env", ...ctx.pairs.map(([key, value]) => `${key}=${value}`), "/bin/sh", "-c", FRAME_SH, nonce, ...argv];
  const routed = route === "login" ? [ctx.login, "-lic", LOGIN_CODE, "herdr-member", ...command] : command;
  const args = kind === "exec" ? ["exec", "--cwd", ctx.checkout, "--timeout", "30", "--", ...routed]
    : ["run", "--rm", "--no-notify", "--cwd", ctx.checkout, "--timeout", "30", "--", ...routed];
  const result = spawnSync("hc", args, { encoding: "utf8", timeout: 60000, stdio: ["ignore", "pipe", "pipe"] });
  const raw = `${result.stdout ?? ""}\n${result.stderr ?? ""}`;
  if (kind === "run" && result.status === 124) {
    const address = /still running as ([A-Za-z0-9/._-]+)/.exec(raw)?.[1] ?? "an unknown address";
    return { timeout: address };
  }
  const all = raw.replace(ESCAPES, "").split("\n").map((line) => line.replace(/\r/g, ""));
  const begin = all.indexOf(`${nonce} begin`);
  const end = all.findIndex((line, index) => index > begin && line.startsWith(`${nonce} end `));
  if (begin < 0 || end < 0) return { status: null, lines: [] };
  // The outer hc result must agree with the complete frame, e.g. hc exiting
  // 11 after a zero frame is a failure, not a pass.
  const framed = Number(all[end].slice(`${nonce} end `.length));
  const status = Number.isInteger(framed) && !result.error && result.status === framed ? framed : null;
  return { status, lines: all.slice(begin + 1, end) };
}

// Design: turn checker output into structured facts so no raw checker,
// version or startup text is printed. Implementation: only exact,
// validated patterns become names; other errors are only counted. Example:
// checkerFacts(["[Error] codex is missing from PATH"]) returns
// ["missing tool codex (checker)"].
function checkerFacts(lines) {
  const facts = [];
  let other = 0;
  for (const line of lines.filter((text) => text.startsWith("[Error] "))) {
    const tool = /^\[Error\] ([A-Za-z0-9._+-]+) is missing from PATH$/.exec(line);
    const name = /^\[Error\] ([A-Za-z_][A-Za-z0-9_]*) is unset, unexported, or empty$/.exec(line);
    if (tool) facts.push(`missing tool ${tool[1]} (checker)`);
    else if (name) facts.push(`${name[1]} unset (checker)`);
    else other++;
  }
  if (other) facts.push(`${other} other checker item(s) failed`);
  return facts;
}

// Design: keep each credential the checker evaluated as a name and status,
// never a value, so attempts can be compared. Implementation: only exact
// checker lines with validated names count. Example:
// credentialFacts(["[OK] GITLAB_TOKEN is exported and nonempty"]) returns
// ["GITLAB_TOKEN set"].
function credentialFacts(lines) {
  const facts = [];
  for (const line of lines) {
    const set = /^\[OK\] ([A-Za-z_][A-Za-z0-9_]*) is exported and nonempty$/.exec(line);
    const unset = /^\[Error\] ([A-Za-z_][A-Za-z0-9_]*) is unset, unexported, or empty$/.exec(line);
    const open = /^\[Note\] ([A-Za-z_][A-Za-z0-9_]*) is unset or empty\. Context7 access is public-only\.$/.exec(line);
    if (set) facts.push(`${set[1]} set`);
    else if (unset) facts.push(`${unset[1]} unset`);
    else if (open) facts.push(`${open[1]} public-only`);
  }
  return facts.sort();
}

// Design: judge one checker and probe pair. Implementation: both outputs are
// framed; a missing, duplicate or malformed probe key is indeterminate.
// Example: evaluate(ctx, "exec", checker, probe) returns {ok, notes,
// problems, summary, cli}.
function evaluate(ctx, kind, checker, probe) {
  const problems = [];
  const passed = checker.status === 0 && checker.lines.includes("Basic environment checks passed.");
  if (!passed) problems.push("the checker failed", ...checkerFacts(checker.lines));
  for (const [text, fact] of SKIPPED) if (checker.lines.some((line) => line.includes(text))) problems.push(fact);
  const notes = checker.lines.includes(PUBLIC_ONLY) ? ["Context7 access is public-only"] : [];
  const credentials = credentialFacts(checker.lines);
  const values = new Map();
  let indeterminate = probe.status !== 0;
  for (const line of probe.lines.filter((text) => text.startsWith("herdr-probe "))) {
    const match = /^herdr-probe ((?:tool |env )?[^=]+)=(.*)$/.exec(line);
    if (!match || values.has(match[1])) indeterminate = true;
    else values.set(match[1], match[2]);
  }
  const keys = ["cwd", "uid", "tty", "helper", "codex_home", "claude_config_dir", "labels",
    ...ctx.tools.map((tool) => `tool ${tool}`), ...ctx.envNames.map((name) => `env ${name}`)];
  if (indeterminate || values.size !== keys.length || keys.some((key) => !values.has(key))) {
    return { ok: false, notes, problems: [...problems, "the probe output is indeterminate"], summary: null };
  }
  if (!sameDir(values.get("cwd"), ctx.checkout)) problems.push("the probe folder is not the checkout");
  if (values.get("uid") !== String(process.getuid())) problems.push("the probe runs as another user");
  if (values.get("helper") !== "ok") problems.push(`herdr-context helper ${values.get("helper")}`);
  for (const tool of ctx.tools) if (values.get(`tool ${tool}`) === "missing") problems.push(`missing tool ${tool}`);
  for (const name of ctx.envNames) if (values.get(`env ${name}`) !== "set") problems.push(`${name} unset`);
  for (const [key, want] of ctx.identity) if (values.get(key) !== want) problems.push(`${key} differs from the requested ${want}`);
  if (kind === "run" && values.get("tty") !== "yes") problems.push("the PTY probe has no terminal");
  return {
    ok: problems.length === 0, notes, problems, cli: values.get(`tool ${ctx.cli}`),
    // Credential statuses join the summary, so a PTY that sees different
    // exports than exec disagrees; only names and statuses are printed.
    summary: JSON.stringify([passed, credentials, ...keys.filter((key) => key !== "tty").map((key) => values.get(key))]),
    env: [...credentials, ...ctx.envNames.map((name) => `${name} ${values.get(`env ${name}`)}`)],
  };
}

// Design: try one route, adding the PTY step for login routes or --pty.
// Example: tryRoute(ctx, "direct", out) returns {ok: true, cli} or a timeout.
function tryRoute(ctx, route, out) {
  let first;
  for (const kind of ["exec", "run"]) {
    if (kind === "run" && route === "direct" && !ctx.pty) break;
    const checker = probeCall(ctx, route, kind, ctx.checker);
    const probe = checker.timeout ? checker : probeCall(ctx, route, kind, ctx.probe);
    if (probe.timeout) return { timeout: probe.timeout };
    const result = evaluate(ctx, kind, checker, probe);
    const label = `${route} ${kind === "exec" ? "exec" : "PTY"} attempt`;
    for (const note of result.notes) out(`[Note] ${label}: ${note}`);
    if (result.ok) out(`[OK] ${label} passed${result.env.length ? `: ${result.env.join(", ")}` : ""}`);
    else out(`[Error] ${label}: ${result.problems.join("; ")}`);
    if (kind === "run" && (!result.ok || result.summary !== first.summary)) {
      out(`[Error] The ${route} PTY probe disagrees with the exec probe.`);
      return { ok: false };
    }
    if (!result.ok) return { ok: false };
    first ??= result;
  }
  return { ok: true, cli: first.cli };
}

// Design: verify the target, then find one reproducible launch route.
// Implementation: direct first, then the login wrapper; a timed-out PTY
// probe stops everything. Example: preflight({...target, source: "/herdr",
// profile: "codex"}, out) returns 0 with "Verified route: direct ...".
function preflight(opts, out) {
  const target = verifyTarget(opts);
  target.lines.forEach((line) => out(line));
  if (!target.ok) return 1;
  const home = process.env.HOME;
  const needed = requiredTools(opts, home);
  if (needed.error) {
    out(`[Error] ${needed.error}`);
    return 1;
  }
  const claudeDir = opts.profile === "codex" ? undefined : `${home}/.${opts.profile}`;
  const pairs = [["PATH", opts.path], ["HERDR_STATUSLINE_LABELS", opts["statusline-labels"] ? "1" : undefined],
    ["CODEX_HOME", opts["codex-home"]], ["CLAUDE_CONFIG_DIR", claudeDir]].filter(([, value]) => value !== undefined);
  const profileArgs = opts["codex-profile"] ? ["codex", "--profile", opts["codex-profile"]] : [opts.profile];
  const ctx = {
    checkout: target.facts.checkout, pairs, pty: Boolean(opts.pty), login: opts["login-shell"] ?? "/bin/zsh",
    tools: needed.tools, envNames: needed.names,
    cli: opts.profile === "codex" ? "codex" : `${home}/.local/bin/claude`,
    // Only the selected profile's directory decides its identity.
    identity: [claudeDir ? ["claude_config_dir", claudeDir] : ["codex_home", opts["codex-home"] ?? "unset"],
      ["labels", opts["statusline-labels"] ? "1" : "unset"]],
    checker: [`${opts.source}/scripts/check-env.zsh`, ...profileArgs],
    probe: ["/bin/sh", "-c", PROBE_SH, "herdr-probe", `${opts.source}/scripts/herdr-context.cjs`, ...needed.tools, "--",
      ...needed.names],
  };
  for (const route of ["direct", "login"]) {
    const result = tryRoute(ctx, route, out);
    if (result.timeout) {
      out(`[Error] The ${route} PTY probe is still running as ${result.timeout}. Inspect it before any retry.`);
      return 1;
    }
    if (!result.ok) continue;
    const core = readJson("hc", ["server", "status", "--json"])?.core;
    if (core?.id !== target.facts.core.id) {
      out("[Error] The Core changed during preflight.");
      return 1;
    }
    // JSON arrays keep paths with spaces literal; CLI arguments and
    // environment overrides stay separate, e.g. cli_args=["--settings","/a b"].
    const wrapper = route === "login" ? [ctx.login, "-lic", LOGIN_CODE, "herdr-member"] : [];
    const cliArgs = opts.settings ? ["--settings", opts.settings]
      : opts["codex-profile"] ? ["--profile", opts["codex-profile"]] : [];
    const overrides = pairs.map(([key, value]) => `${key}=${value}`);
    out(`Verified route: ${route} core=${core.name}/${core.id} cwd=${ctx.checkout} wrapper=${JSON.stringify(wrapper)} cli=${result.cli} cli_args=${JSON.stringify(cliArgs)} overrides=${JSON.stringify(overrides)} profile=${profileArgs.join(" ")}`);
    return 0;
  }
  out("Next check: expose missing tools on the Core or login PATH and rerun preflight. For missing credentials, use a prepared shell and its same-shell recheck under Launch preflight; preflight cannot see that shell's exports.");
  return 1;
}

// Design: dispatch a subcommand and map outcomes to exit codes. Example:
// main(["target", ...flags]) returns 0, 1 or 2.
function main(argv) {
  const [command, ...rest] = argv;
  try {
    if (command === "target") {
      const opts = parseArgs(rest, TARGET_FLAGS);
      checkTargetFlags(opts);
      const result = verifyTarget(opts);
      process.stdout.write(`${result.lines.join("\n")}\n`);
      return result.ok ? 0 : 1;
    }
    if (command === "preflight") {
      const opts = parseArgs(rest, PREFLIGHT_FLAGS);
      checkPreflightFlags(opts);
      return preflight(opts, (line) => process.stdout.write(`${line}\n`));
    }
    throw new UsageError("Use target or preflight.");
  } catch (error) {
    if (!(error instanceof UsageError)) throw error;
    process.stderr.write(`Usage error: ${error.message}\n`);
    return 2;
  }
}

process.exitCode = main(process.argv.slice(2));

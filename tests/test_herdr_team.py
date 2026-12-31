"""Run the team helper against stub hc and herdr-app commands in scratch."""

import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts/herdr-team.cjs"
NODE = shutil.which("node") or "node"

# Design: one stub stands in for hc and herdr-app so tests never reach a real
# Core, window or agent. Implementation: it logs argv to calls.jsonl, serves
# JSON fixtures, runs `hc exec` argv with a Core-like environment and runs
# `hc run` argv under a real PTY. Example: `hc get -- t1` prints hc-get.json.
STUB = r'''
import json, os, pathlib, subprocess, sys
home = pathlib.Path(os.environ["HOME"])
args = [pathlib.Path(sys.argv[0]).name, *sys.argv[1:]]
with open(home / "calls.jsonl", "a") as log:
    log.write(json.dumps(args) + "\n")
def serve(name):
    sys.stdout.write((home / name).read_text())
    sys.exit(0)
if args[:3] == ["hc", "get", "--"]: serve("hc-get.json")
if args[1:] == ["server", "status", "--json"]: serve("core.json")
if args == ["herdr-app", "ls"]: serve("app-ls.json")
if args == ["herdr-app", "status"]: serve("app-status.json")
if args[0] == "hc" and args[1] in ("exec", "run") and "--" in args:
    split = args.index("--")
    opts, argv = args[2:split], args[split + 1:]
    cwd = opts[opts.index("--cwd") + 1]
    env = {"HOME": str(home), "PATH": (home / "core-path").read_text()}
    env.update(json.loads((home / "core-exports.json").read_text()))
    if args[1] == "exec":
        result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True)
        lines = (result.stdout + result.stderr).splitlines(keepends=True)
        mode = (home / "probe-filter").read_text() if (home / "probe-filter").exists() else ""
        if "herdr-probe" in argv and mode:
            copies = 2 if mode == "dup" else 0
            lines = [kept for line in lines
                     for kept in ([line] * copies if line.startswith("herdr-probe codex_home=") else [line])]
        sys.stdout.write("".join(lines))
        outer = (home / "outer-exit").read_text().split() if (home / "outer-exit").exists() else []
        sys.exit(int(outer[1]) if outer[:1] == ["exec"] else result.returncode)
    if (home / "timeout").exists():
        print("[hc] still running as t99", file=sys.stderr)
        sys.exit(124)
    import pty
    if (home / "run-path").exists():
        env["PATH"] = (home / "run-path").read_text()
    env["HC_TERMINAL_ID"] = "t99"
    os.chdir(cwd)
    os.environ.clear()
    os.environ.update(env)
    code = os.waitstatus_to_exitcode(pty.spawn(argv))
    outer = (home / "outer-exit").read_text().split() if (home / "outer-exit").exists() else []
    sys.exit(int(outer[1]) if outer[:1] == ["run"] else code)
sys.exit(1)
'''


class Base(unittest.TestCase):
    """Build a scratch lead pane in space sp1, e.g. t1 running codex in repo/."""

    def setUp(self):
        """Create scratch folders, stubs and fixtures; nothing touches real state."""
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.home = self.root / "home"
        self.repo = self.root / "repo"
        self.stale = self.root / "stale"
        self.pbin = self.root / "pbin"
        for folder in (self.home / ".local/bin", self.repo, self.stale, self.pbin):
            folder.mkdir(parents=True)
        self.link = self.root / "link"
        self.link.symlink_to(self.repo)
        stub = self.pbin / "stub.py"
        stub.write_text(f"#!{sys.executable} -I\n{STUB}")
        stub.chmod(0o700)
        for name in ("hc", "herdr-app"):
            (self.pbin / name).symlink_to(stub)
        (self.pbin / "python3").symlink_to(sys.executable)
        self.hc_get = {"address": "t1", "state": "live", "parent": None, "cwd": str(self.stale),
                       "labels": {"herdr.space": "sp1", "herdr.tab": "tb1"},
                       "foreground": {"name": "codex", "cwd": str(self.repo)}}
        self.core = {"core": {"id": "c1", "name": "core-a"}, "version": "0.1.23"}
        self.app_ls = {"recent": [], "spaces": [{
            "id": "sp1", "name": "herdr", "folder": str(self.stale), "machine": None,
            "tabs": [{"id": "tb1", "terminals": [{"pane": "p1", "terminal": "t1"},
                                                  {"pane": "p2", "terminal": "t2"}]}]}]}
        self.app_status = {"space": "sp1", "tab": "tb1", "focused_pane": "p1"}

    def target_args(self, checkout=None, cli="codex"):
        """Vary the lead independently of the profile, e.g. --cli grok with a Codex member."""
        return ["--lead", "t1", "--cli", cli, "--checkout", str(checkout or self.link),
                "--space", "sp1"]

    def run_helper(self, *args, status=0, lead="t1"):
        """Write fixtures, run the helper and check exit and both streams."""
        (self.home / "calls.jsonl").unlink(missing_ok=True)
        for name, data in (("hc-get", self.hc_get), ("core", self.core),
                           ("app-ls", self.app_ls), ("app-status", self.app_status)):
            (self.home / f"{name}.json").write_text(data if isinstance(data, str) else json.dumps(data))
        env = dict(HOME=str(self.home), PATH=str(self.pbin), HC_TERMINAL_ID=lead)
        result = subprocess.run([NODE, HELPER, *args], cwd=self.link, env=env,
                                capture_output=True, text=True)
        output = result.stdout + result.stderr
        for leaked in ("private-fixture", "inherited-pane", "BANNER"):
            self.assertNotIn(leaked, output)
        self.assertEqual(result.returncode, status, output)
        return output

    def calls(self):
        """Return logged stub calls, e.g. [["hc", "get", "--", "t1"], ...]."""
        log = self.home / "calls.jsonl"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


class Target(Base):
    """The read-only target check passes, warns or fails before any probe."""

    ALLOWED = [["hc", "get", "--", "t1"], ["hc", "server", "status", "--json"],
               ["herdr-app", "ls"], ["herdr-app", "status"]]

    def check(self, *args, **kwargs):
        """Run `target` and allow only the four read-only calls."""
        output = self.run_helper("target", *(args or self.target_args()), **kwargs)
        for call in self.calls():
            self.assertIn(call, self.ALLOWED)
        return output

    def test_pass_symlink_stale_folders(self):
        """A symlinked checkout passes; stale launch and space folders only warn."""
        output = self.check()
        self.assertEqual(output.count("[Warn]"), 2, output)
        self.assertIn("core-a/c1", output)
        self.assertIn(str(self.repo), output)

    def test_displayed_space_warns(self):
        """Another displayed space warns without redirecting the target."""
        self.app_status["space"] = "sp9"
        self.assertIn("[Warn] The window shows space sp9", self.check())

    def test_grok(self):
        """Pair each Grok binary name with independent status evidence, including no status."""
        args = self.target_args(cli="grok")
        for name in ("grok", "grok-macos-aarch64", "agent-host", "agent-host-2.0.31-macos-aarch64"):
            with self.subTest(name=name):
                self.hc_get["foreground"]["name"] = name
                self.hc_get.pop("status", None)
                self.assertIn("The lead reports program none, not grok.", self.check(*args, status=1))
                self.hc_get["status"] = {"app": "claude-code"}
                self.assertIn("The lead reports program claude-code, not grok.", self.check(*args, status=1))
                self.hc_get["status"] = {"app": "grok"}
                self.assertIn(f"runs grok ({name}) in {self.repo}", self.check(*args))
        self.assertIn("not codex.", self.check(status=1))
        for name in ("claude", "grokker", "agent-hosting"):
            with self.subTest(name=name):
                self.hc_get["foreground"]["name"] = name
                self.assertIn(f"The lead's foreground CLI is {name}, not grok.", self.check(*args, status=1))

    def test_failures(self):
        """Each incomplete or conflicting fact fails before any probe, e.g. state finished."""
        def edit(fixture, change):
            return lambda: change(getattr(self, fixture))
        cases = [
            ("address", edit("hc_get", lambda d: d.update(address="t5"))),
            ("foreground CLI", edit("hc_get", lambda d: d["foreground"].update(name="claude"))),
            ("same directory", edit("hc_get", lambda d: d["foreground"].update(cwd=str(self.stale)))),
            ("herdr.space label is sp9", edit("hc_get", lambda d: d["labels"].update({"herdr.space": "sp9"}))),
            ("recheck", edit("hc_get", lambda d: d["labels"].pop("herdr.space"))),
            ("remote", edit("app_ls", lambda d: d["spaces"][0].update(machine="vps"))),
            ("not in the active", edit("app_ls", lambda d: d.update(recent=d["spaces"], spaces=[]))),
            ("2 spaces", edit("app_ls", lambda d: d["spaces"].append(copy.deepcopy(d["spaces"][0])))),
            ("2 panes", edit("app_ls", lambda d: d["spaces"][0]["tabs"][0]["terminals"].append(
                {"pane": "p9", "terminal": "t1"}))),
            ("herdr.tab", edit("hc_get", lambda d: d["labels"].update({"herdr.tab": "tb9"}))),
            ("foreground", edit("hc_get", lambda d: d.update(foreground=None))),
            ("not live", edit("hc_get", lambda d: d.update(state="finished"))),
            ("Core ID", edit("core", lambda d: d["core"].pop("id"))),
            ("herdr-app status", lambda: setattr(self, "app_status", {})),
            ("herdr-app ls", lambda: setattr(self, "app_ls", "not json")),
            ("tab or pane ID", edit("app_ls", lambda d: d["spaces"][0]["tabs"][0]["terminals"][0].pop("pane"))),
        ]
        pristine = copy.deepcopy((self.hc_get, self.core, self.app_ls, self.app_status))
        for expected, change in cases:
            with self.subTest(expected=expected):
                self.hc_get, self.core, self.app_ls, self.app_status = copy.deepcopy(pristine)
                change()
                output = self.check(status=1)
                self.assertIn("[Error]", output)
                self.assertIn(expected, output)
        with self.subTest(expected="HC_TERMINAL_ID"):
            self.hc_get, self.core, self.app_ls, self.app_status = copy.deepcopy(pristine)
            self.assertIn("HC_TERMINAL_ID", self.check(status=1, lead="t5"))
            self.assertEqual(self.calls(), [])

    def test_checkout_spelling(self):
        """Only the same physical directory passes, e.g. a trailing slash."""
        self.check(*self.target_args(f"{self.repo}/"))
        try:
            (self.root / "Repo").mkdir()
        except FileExistsError:
            self.check(*self.target_args(self.root / "REPO"))
        else:
            self.assertIn("same directory", self.check(*self.target_args(self.root / "Repo"), status=1))

    def test_usage(self):
        """Reject bad arguments before probes, e.g. --cli other exits 2 with the CLI list."""
        self.run_helper("target", "--lead", "t1", status=2)
        self.run_helper("target", *self.target_args("repo"), status=2)
        self.run_helper("other", status=2)
        self.assertIn("--cli must be codex, claude or grok.", self.check(*self.target_args(cli="other"), status=2))


LOGIN = r'''#!/bin/sh
if [ -f "$HOME/login-path" ]; then read -r extra < "$HOME/login-path"; PATH="$extra:$PATH"; export PATH; fi
export LOGIN_VAR=1
if [ -e "$HOME/key-outside-pty" ] && [ ! -t 1 ]; then export CONTEXT7_API_KEY=private-fixture; fi
if [ -e "$HOME/hostile-login" ]; then
  export CODEX_HOME=/hostile CLAUDE_CONFIG_DIR=/hostile PATH=/hostile HERDR_STATUSLINE_LABELS=0
fi
printf '\033]1337;ShellIntegrationVersion=14\007'
echo "[OK] BANNER private-fixture" >&2
printf '[Error] private-fixture is missing from PATH\nherdr-probe cwd=/elsewhere\n'
printf '\033]1337;RemoteHost=x@y\007'
shift 3
exec "$@"
'''


class Preflight(Base):
    """Profile preflight runs the real checker and probe through stub routes."""

    def setUp(self):
        """Add a Core PATH, a login shell stub and synthetic profiles."""
        super().setUp()
        self.cbin = self.root / "cbin"
        self.cbin.mkdir()
        for tool in ("cmp", "awk", "jq", "id"):
            (self.cbin / tool).symlink_to(shutil.which(tool) or f"/usr/bin/{tool}")
        for tool in ("hc", "git", "node", "npm", "npx"):
            (self.cbin / tool).symlink_to("/usr/bin/false")
        self.script(self.cbin / "uv", 'echo "$TEST_PYTHON"')
        # A version probe that inherits the pane ID fails, so a passing PTY
        # route proves the checker's nested isolation.
        for cli in (self.cbin / "codex", self.home / ".local/bin/claude"):
            self.script(cli, '[ -n "${HC_TERMINAL_ID+x}" ] && exit 1\necho fixture')
        self.helper = self.home / ".local/bin/herdr-context"
        shutil.copyfile(ROOT / "scripts/herdr-context.cjs", self.helper)
        self.helper.chmod(0o700)
        self.rbin = self.root / "rbin"
        shutil.copytree(self.cbin, self.rbin, symlinks=True)
        (self.rbin / "uv").unlink()
        self.login = self.root / "login"
        self.login.write_text(LOGIN)
        self.login.chmod(0o700)
        self.plug = self.root / "plug"
        self.core_path = f"{self.cbin}:{self.home}/.local/bin"
        self.exports = {"TEST_PYTHON": sys.executable}
        self.write_configs()

    def script(self, path, body):
        """Write an executable sh stub, e.g. uv printing the test Python."""
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o700)

    def write_configs(self, codex="", work="", settings=None, claude=None, plugin=None, mcp=None):
        """Reset synthetic profiles, e.g. one enabled plugin with an LSP."""
        for name, text in ((".codex/config.toml", codex), (".codex/work.config.toml", work),
                           (".claude/settings.json", json.dumps(settings or {})),
                           (".claude-k/settings.json", "{}")):
            (self.home / name).parent.mkdir(exist_ok=True)
            (self.home / name).write_text(text)
        (self.home / ".claude/.claude.json").unlink(missing_ok=True)
        if claude is not None:
            (self.home / ".claude/.claude.json").write_text(json.dumps(claude))
        installed = {"plugins": {"p@m": [{"scope": "user", "installPath": str(self.plug)}]}}
        (self.home / ".claude/plugins").mkdir(exist_ok=True)
        (self.home / ".claude/plugins/installed_plugins.json").write_text(json.dumps(installed))
        shutil.rmtree(self.plug, ignore_errors=True)
        (self.plug / ".claude-plugin").mkdir(parents=True)
        (self.plug / ".claude-plugin/plugin.json").write_text(json.dumps(plugin or {}))
        if mcp is not None:
            (self.plug / ".mcp.json").write_text(mcp)

    def preflight(self, *extra, profile="codex", status=0, run_path=None, cli="codex"):
        """Run the stub routes for a lead and a member, e.g. Grok checking Claude."""
        (self.home / "core-path").write_text(self.core_path)
        (self.home / "core-exports.json").write_text(json.dumps(self.exports))
        (self.home / "run-path").unlink(missing_ok=True)
        if run_path:
            (self.home / "run-path").write_text(run_path)
        return self.run_helper("preflight", *self.target_args(cli=cli), "--source", str(ROOT),
                               "--profile", profile, "--login-shell", str(self.login), *extra,
                               status=status)

    def routes(self):
        """Return exec and run calls without the random output frame.

        Each call carries `/bin/sh -c FRAME herdr-frame-<uuid>` before the
        checker or probe argv; it is checked and removed, e.g. leaving
        [..., "/usr/bin/env", "PATH=/x", ".../check-env.zsh", "codex"].
        """
        routes = []
        for call in self.calls():
            if call[:2] in (["hc", "exec"], ["hc", "run"]):
                start = call.index("/bin/sh")
                self.assertEqual(call[start + 1], "-c")
                self.assertTrue(call[start + 3].startswith("herdr-frame-"))
                routes.append(call[:start] + call[start + 4:])
        return routes

    def move_codex_to_login(self):
        """Leave codex only on the login PATH."""
        lbin = self.root / "lbin"
        lbin.mkdir()
        (self.cbin / "codex").rename(lbin / "codex")
        (self.home / "login-path").write_text(str(lbin))

    def test_profiles_direct(self):
        """Every profile verifies directly with the exact checker argv."""
        checker = str(ROOT / "scripts/check-env.zsh")
        for profile, extra in (("codex", ()), ("codex", ("--codex-profile", "work")),
                               ("claude", ()), ("claude-k", ())):
            with self.subTest(profile=profile, extra=extra):
                self.assertIn("Verified route: direct", self.preflight(*extra, profile=profile))
                pairs = [] if profile == "codex" else [f"CLAUDE_CONFIG_DIR={self.home}/.{profile}"]
                tail = ["codex", "--profile", "work"] if extra else [profile]
                routes = self.routes()
                self.assertEqual(len(routes), 2)
                self.assertEqual(routes[0], ["hc", "exec", "--cwd", str(self.repo), "--timeout", "30", "--",
                                             "/usr/bin/env", *pairs, checker, *tail])

    def test_grok_lead(self):
        """A Grok lead can verify both member profiles, but --profile grok is invalid."""
        self.hc_get["foreground"]["name"] = "agent-host-2.0.31-macos-aarch64"
        self.hc_get["status"] = {"app": "grok"}
        for profile in ("codex", "claude"):
            with self.subTest(profile=profile):
                output = self.preflight(cli="grok", profile=profile)
                self.assertIn("Verified route: direct", output)
                self.assertIn(f"profile={profile}", output)
        self.preflight(cli="grok", profile="grok", status=2)
        self.assertEqual(self.calls(), [])

    def test_login_recovery(self):
        """A tool only on the login PATH verifies through login exec and PTY."""
        self.move_codex_to_login()
        self.assertIn("Verified route: login", self.preflight())
        self.assertEqual([call[1] for call in self.routes()], ["exec"] * 4 + ["run"] * 2)

    def test_pty_disagreement(self):
        """A PTY result that differs fails, and --pty never skips the PTY step."""
        run_path = f"{self.rbin}:{self.home}/.local/bin"
        self.assertIn("PTY probe disagrees", self.preflight("--pty", status=1, run_path=run_path))
        self.assertEqual([call[1] for call in self.routes()][:4], ["exec", "exec", "run", "run"])
        self.move_codex_to_login()
        self.assertIn("PTY probe disagrees", self.preflight(status=1, run_path=run_path))

    def test_timeout(self):
        """A timed-out PTY probe is reported by address and nothing runs after it."""
        (self.home / "timeout").touch()
        self.assertIn("still running as t99", self.preflight("--pty", status=1))
        self.assertEqual(self.calls()[-1][:2], ["hc", "run"])

    def test_login_overrides(self):
        """Overrides follow the login sentinel, so startup exports cannot replace them."""
        (self.home / "hostile-login").touch()
        path = f"{self.cbin}:{self.home}/.local/bin"
        codex_home = str(self.home / ".codex")
        output = self.preflight("--path", path, "--statusline-labels", "--codex-home", codex_home,
                                "--require-env", "LOGIN_VAR")
        self.assertIn("Verified route: login", output)
        tail = [str(self.login), "-lic", 'exec "$@"', "herdr-member", "/usr/bin/env", f"PATH={path}",
                "HERDR_STATUSLINE_LABELS=1", f"CODEX_HOME={codex_home}",
                str(ROOT / "scripts/check-env.zsh"), "codex"]
        routes = self.routes()
        self.assertEqual(routes[2], ["hc", "exec", "--cwd", str(self.repo), "--timeout", "30", "--", *tail])
        self.assertEqual(routes[4], ["hc", "run", "--rm", "--no-notify", "--cwd", str(self.repo),
                                     "--timeout", "30", "--", *tail])

    def test_indeterminate_probe(self):
        """A dropped or duplicated probe key fails as indeterminate."""
        for mode in ("dup", "drop"):
            with self.subTest(mode=mode):
                (self.home / "probe-filter").write_text(mode)
                self.assertIn("indeterminate", self.preflight(status=1))

    def test_tools(self):
        """Effective settings decide required tools, e.g. a plugin's .mcp.json command."""
        lsp = {"lspServers": {"x": {"command": "missing-lsp"}}}
        cases = [
            ("pyright-langserver", "codex", {}, ("--require", "pyright-langserver")),
            (None, "codex", {"codex": '[mcp_servers.x]\ncommand = "missing-x"\nenabled = false\n'}, ()),
            ("dart", "codex", {"codex": '[mcp_servers.dart]\ncommand = "dart"\n'}, ()),
            ("dart", "codex", {"codex": '[plugins."dart-flutter@dart-flutter"]\nenabled = true\n'}, ()),
            (None, "codex", {"codex": '[plugins."dart-flutter@dart-flutter"]\nenabled = true\n',
                             "work": '[plugins."dart-flutter@dart-flutter"]\nenabled = false\n'},
             ("--codex-profile", "work")),
            ("missing-lsp", "claude", {"settings": {"enabledPlugins": {"p@m": True}}, "plugin": lsp}, ()),
            ("missing-mcp", "claude", {"settings": {"enabledPlugins": {"p@m": True}},
                                       "mcp": '{"mcpServers": {"y": {"command": "missing-mcp"}}}'}, ()),
            ("p@m", "claude", {"settings": {"enabledPlugins": {"p@m": True}}, "mcp": "{"}, ()),
            ("missing-lsp", "claude", {"plugin": lsp}, ("--settings", "on")),
            (None, "claude", {"settings": {"enabledPlugins": {"p@m": True}}, "plugin": lsp},
             ("--settings", "off")),
            ("p@m", "claude", {"settings": {"enabledPlugins": {"p@m": True}},
                               "mcp": '{"mcpServers": {"y": {"args": ["x"]}}}'}, ()),
            ("REQUIRED_X unset", "claude", {"settings": {"enabledPlugins": {"p@m": True}},
                                            "mcp": '{"y": {"command": "npx", "env": {"X": "${REQUIRED_X}"}}}'}, ()),
            (None, "claude", {"settings": {"enabledPlugins": {"p@m": True}},
                              "plugin": {"mcpServers": {"z": {"command": "${CLAUDE_PLUGIN_ROOT}/z"}}}}, ()),
        ]
        for value, name in (("on", True), ("off", False)):
            (self.root / f"{value}.json").write_text(json.dumps({"enabledPlugins": {"p@m": name}}))
        for expected, profile, configs, extra in cases:
            with self.subTest(expected=expected, configs=configs, extra=extra):
                self.write_configs(**configs)
                self.script(self.plug / "z", "exit 0")
                extra = tuple(str(self.root / f"{a}.json") if a in ("on", "off") else a for a in extra)
                output = self.preflight(*extra, profile=profile, status=1 if expected else 0)
                if expected:
                    self.assertIn(expected, output)
        with self.subTest(expected="exported placeholder"):
            self.write_configs(settings={"enabledPlugins": {"p@m": True}},
                               mcp='{"y": {"command": "npx", "env": {"X": "${REQUIRED_X}"}}}')
            self.exports["REQUIRED_X"] = "private-fixture"
            self.preflight(profile="claude")
        with self.subTest(expected="jq"):
            self.write_configs(claude={"mcpServers": {"z": {"command": "/bin/sh", "env": {"T": "${X}"}}}})
            (self.cbin / "jq").unlink()
            self.assertIn("jq", self.preflight(profile="claude", status=1))

    def test_plugin_servers(self):
        """Check effective servers by running preflight on each manifest and its files.

        For example, a later definition using npx can replace a missing tool.
        """
        def lsp(command, name="x"):
            """Map a name to a Python LSP command, e.g. lsp("npx", "lspServers") tests a bare name."""
            return {name: {"command": command, "extensionToLanguage": {".py": "python"}}}

        def mcp(command, name="y"):
            """Give a stale MCP command an unset variable to catch incomplete replacement.

            For example, mcp("npx") replacing mcp("gone") must drop the STALE_X requirement.
            """
            return {name: {"command": command, "env": {"X": "${STALE_X}"} if command == "gone" else {}}}

        cases = [
            # (expected text or "" for a verified route, manifest, files in the plugin root)
            ("missing tool gone", {}, {".lsp.json": lsp("gone")}),
            ("", {}, {".lsp.json": lsp("npx")}),
            ("", {"lspServers": "./.lsp.json"}, {".lsp.json": lsp("npx")}),
            ("p@m", {}, {".lsp.json": []}),
            ("p@m", {"lspServers": "./s.json"}, {}),
            ("p@m", {"mcpServers": "./s.json"}, {}),
            ("", {"lspServers": "./s.json"}, {"s.json": {"lspServers": lsp("npx")}}),
            ("", {"mcpServers": "./s.json"}, {"s.json": {"mcpServers": mcp("npx")}}),
            # An LSP file is a bare map, so a server can share the wrapper's name.
            ("", {}, {".lsp.json": lsp("npx", "lspServers")}),
            ("missing tool gone", {}, {".lsp.json": lsp("gone", "lspServers")}),
            ("", {"lspServers": "./s.json"}, {"s.json": lsp("npx", "lspServers")}),
            ("missing tool gone", {"lspServers": "./s.json"}, {"s.json": lsp("gone", "lspServers")}),
            ("", {"lspServers": lsp("npx", "lspServers")}, {".lsp.json": lsp("gone", "lspServers")}),
            ("missing tool gone", {"lspServers": lsp("gone", "lspServers")},
             {".lsp.json": lsp("npx", "lspServers")}),
            # In an MCP file that key is always the wrapper, so the server name is missing.
            ("p@m", {}, {".mcp.json": mcp("npx", "mcpServers")}),
            ("p@m", {"mcpServers": "./s.json"}, {"s.json": mcp("gone", "mcpServers")}),
            ("p@m", {}, {".mcp.json": {"mcpServers": {"type": "http", "url": "https://example.invalid/mcp"}}}),
            # In a wrapper, even command and type can be server names.
            ("", {}, {".lsp.json": {"lspServers": lsp("npx", "command")}}),
            ("", {}, {".mcp.json": {"mcpServers": mcp("npx", "type")}}),
            ("p@m", {"mcpServers": [mcp("npx"), "./s.json"]}, {}),
            ("", {"mcpServers": "https://example.invalid/s.mcpb"}, {}),
            ("p@m", {"lspServers": "https://example.invalid/s.json"}, {}),
            ("p@m", {"mcpServers": "http://example.invalid/s.mcpb"}, {}),
            ("", {"lspServers": [lsp("npx")]}, {}),
            ("", {"mcpServers": [mcp("npx")]}, {}),
            ("missing tool gone", {"lspServers": ["./s.json", lsp("npx", "z")]}, {"s.json": lsp("gone")}),
            ("p@m", {"lspServers": [[lsp("npx")]]}, {}),
            ("", {"mcpServers": mcp("npx")}, {".mcp.json": {"mcpServers": mcp("gone")}}),
            ("", {"mcpServers": mcp("npx")}, {".mcp.json": mcp("gone")}),
            ("", {"mcpServers": [mcp("gone"), mcp("npx")]}, {}),
            ("", {"lspServers": lsp("npx")}, {".lsp.json": lsp("gone")}),
            ("missing tool gone", {"mcpServers": mcp("gone")}, {".mcp.json": mcp("npx")}),
            ("missing tool gone", {"mcpServers": mcp("npx")}, {".mcp.json": mcp("gone", "other")}),
            ("missing tool gone", {"mcpServers": mcp("npx")}, {".lsp.json": lsp("gone", "y")}),
        ]
        for expected, plugin, files in cases:
            with self.subTest(expected=expected, plugin=plugin, files=files):
                self.write_configs(settings={"enabledPlugins": {"p@m": True}}, plugin=plugin)
                for name, data in files.items():
                    (self.plug / name).write_text(json.dumps(data))
                self.assertIn(expected, self.preflight(profile="claude", status=1 if expected else 0))

    def test_keys(self):
        """Public Context7 passes; a required key must be set and is never printed."""
        shutil.copyfile(ROOT / "codex/config.toml", self.home / ".codex/config.toml")
        self.assertIn("public-only", self.preflight())
        self.assertIn("CONTEXT7_API_KEY unset", self.preflight("--require-env", "CONTEXT7_API_KEY", status=1))
        self.exports["CONTEXT7_API_KEY"] = "private-fixture"
        self.preflight("--require-env", "CONTEXT7_API_KEY")

    def test_hostile_quoting(self):
        """Shell-like text in paths stays literal argv and never runs."""
        weird = "a b'\"$(touch pwned)"
        checkout = self.root / f"repo {weird}"
        checkout.mkdir()
        self.link.unlink()
        self.link.symlink_to(checkout)
        self.hc_get["foreground"]["cwd"] = str(checkout)
        folder = self.root / f"p {weird}"
        folder.mkdir()
        path = f"{folder}:{self.cbin}:{self.home}/.local/bin"
        self.preflight("--path", path)
        self.assertEqual(self.routes()[0], ["hc", "exec", "--cwd", str(checkout), "--timeout", "30", "--",
                                            "/usr/bin/env", f"PATH={path}",
                                            str(ROOT / "scripts/check-env.zsh"), "codex"])
        self.assertEqual(list(self.root.rglob("pwned")), [])

    def test_helper_without_pane(self):
        """Without a pane ID, absent, stale and shadowed helpers fail."""
        shadow = self.root / "shadow"
        shadow.mkdir()
        shutil.copyfile(self.helper, shadow / "herdr-context")
        (shadow / "herdr-context").chmod(0o700)
        for state in ("absent", "stale", "shadowed"):
            with self.subTest(state=state):
                shutil.copyfile(ROOT / "scripts/herdr-context.cjs", self.helper)
                self.helper.chmod(0o700)
                self.core_path = f"{self.cbin}:{self.home}/.local/bin"
                if state == "absent":
                    self.helper.unlink()
                elif state == "stale":
                    self.helper.write_text("stale")
                else:
                    self.core_path = f"{shadow}:{self.core_path}"
                self.assertIn(f"helper {state}", self.preflight(status=1))

    def test_usage_and_target_first(self):
        """Arbitrary --env and relative --path exit 2; target failures stop probes."""
        self.preflight("--env", "A=b", status=2)
        self.preflight("--path", "rel/bin", status=2)
        self.hc_get["address"] = "t5"
        self.preflight(status=1)
        self.assertEqual(self.routes(), [])
        self.hc_get["address"] = "t1"
        self.app_ls["spaces"][0]["tabs"][0]["terminals"][0].pop("pane")
        self.preflight(status=1)
        self.assertEqual(self.routes(), [])

    def test_settings_route(self):
        """The verified route repeats --settings as a literal CLI argument."""
        settings = self.root / "my settings.json"
        settings.write_text('{"enabledPlugins": {}}')
        output = self.preflight("--settings", str(settings), profile="claude")
        cli_args = json.dumps(["--settings", str(settings)], separators=(",", ":"))
        overrides = json.dumps([f"CLAUDE_CONFIG_DIR={self.home}/.claude"], separators=(",", ":"))
        self.assertIn(f"cli_args={cli_args}", output)
        self.assertIn(f"overrides={overrides}", output)

    def test_outer_failure(self):
        """A nonzero hc exit after a complete zero frame fails, including the PTY."""
        (self.home / "outer-exit").write_text("exec 11")
        self.preflight(status=1)
        (self.home / "outer-exit").write_text("run 11")
        self.assertIn("PTY probe disagrees", self.preflight("--pty", status=1))
        (self.home / "outer-exit").unlink()
        self.assertIn("Verified route: direct", self.preflight("--pty"))

    def test_codex_cli_args(self):
        """A named Codex profile is a literal CLI argument; the default has none."""
        self.assertIn('cli_args=["--profile","work"]', self.preflight("--codex-profile", "work"))
        self.assertIn("cli_args=[]", self.preflight())

    def test_credential_consistency(self):
        """Credential statuses are reported without values and must match in the PTY."""
        (self.home / ".codex/work.config.toml").write_text(
            '[mcp_servers.gitlab]\ncommand = "npx"\nenv_vars = ["GITLAB_TOKEN"]\n')
        self.exports["GITLAB_TOKEN"] = "private-fixture"
        self.assertIn("GITLAB_TOKEN set", self.preflight("--codex-profile", "work"))
        shutil.copyfile(ROOT / "codex/config.toml", self.home / ".codex/config.toml")
        self.move_codex_to_login()
        self.assertIn("public-only", self.preflight())
        (self.home / "key-outside-pty").touch()
        self.assertIn("PTY probe disagrees", self.preflight(status=1))

    def test_codex_commands(self):
        """--commands lists enabled stdio commands plus dart for the enabled plugin."""
        config = self.root / "c.toml"
        config.write_text('[mcp_servers.a]\ncommand = "tool-a"\n[mcp_servers.b]\ncommand = "tool-b"\n'
                          'enabled = false\n[mcp_servers.c]\nurl = "https://example.invalid"\n'
                          '[plugins."dart-flutter@dart-flutter"]\nenabled = true\n')
        parser = [sys.executable, "-IB", str(ROOT / "scripts/check-codex-config.py")]
        def run(*args):
            result = subprocess.run([*parser, *args], capture_output=True, text=True)
            return result.returncode, result.stdout
        self.assertEqual(run("--commands", config), (0, "dart\ntool-a\n"))
        self.assertEqual(run(config), (0, ""))
        config.write_text('[plugins."dart-flutter@dart-flutter"]\nenabled = "yes"\n')
        self.assertEqual(run("--commands", config)[0], 1)


if __name__ == "__main__":
    unittest.main()

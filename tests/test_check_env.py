"""Run the offline checker with synthetic profiles and no real agent commands."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class Environment(unittest.TestCase):
    """Exercise the shell and its parsers together, including profile overlays."""

    def setUp(self):
        """Build a temporary launch pane with real parsers and stub version probes."""
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name)
        self.bin = self.home / ".local/bin"
        self.bin.mkdir(parents=True)
        self.helper = self.bin / "herdr-context"
        shutil.copyfile(ROOT / "scripts/herdr-context.cjs", self.helper)
        self.helper.chmod(0o700)
        for tool in ("cmp", "awk", "jq"):
            (self.bin / tool).symlink_to(shutil.which(tool))
        for tool in ("hc", "git", "node", "npm", "npx"):
            (self.bin / tool).symlink_to("/usr/bin/false")
        (self.bin / "uv").write_text('#!/bin/sh\necho "$TEST_PYTHON"\n')
        (self.bin / "uv").chmod(0o700)
        for tool in ("claude", "codex"):
            probe = self.bin / tool
            probe.write_text('#!/bin/sh\necho "fixture${HC_TERMINAL_ID+ inherited-pane}"\n')
            probe.chmod(0o700)
        self.config = self.home / ".codex/config.toml"
        self.config.parent.mkdir()
        self.config.write_text("")
        self.mcp = self.home / ".claude/.claude.json"
        self.mcp.parent.mkdir()
        (self.mcp.parent / "settings.json").write_text("{}")

    def check(self, *args, status=0, checker=ROOT / "scripts/check-env.zsh", **exports):
        """Limit child exports and check both streams, e.g. from a symlink missing its companion."""
        env = dict(HOME=str(self.home), PATH=str(self.bin), TEST_PYTHON=sys.executable,
                   HC_TERMINAL_ID="t7", **exports)
        result = subprocess.run(["/bin/sh", checker, *args],
                                cwd=self.home, env=env, capture_output=True, text=True)
        output = result.stdout + result.stderr
        self.assertNotIn("private-fixture", output)
        self.assertNotIn("FORGED", output)
        self.assertEqual(result.returncode, status, output)
        return output

    def install_grok(self):
        """Install the shipped templates and a version-only stub in scratch.

        Echo the probe's home and any inherited pane ID so the test can
        distinguish /dev/null from a real configuration directory.
        """
        self.grok = self.home / ".grok"
        self.hooks = self.grok / "hooks/herdr-context.json"
        self.hooks.parent.mkdir(parents=True)
        self.toml = self.grok / "config.toml"
        shutil.copyfile(ROOT / "grok/config.toml", self.toml)
        shutil.copyfile(ROOT / "grok/hooks.json", self.hooks)
        self.footer = self.home / ".claude/herdr-statusline.sh"
        self.footer.write_text("#!/bin/sh\nexit 1\n")
        self.footer.chmod(0o700)
        self.probe = self.bin / "grok"
        self.probe.write_text('#!/bin/sh\n[ "$*" = --version ] || exit 1\n'
                              'echo "fixture $GROK_HOME${HC_TERMINAL_ID+ inherited-pane=$HC_TERMINAL_ID}"\n')
        self.probe.chmod(0o700)

    def test_grok(self):
        """Exercise each diagnostic independently, e.g. a missing footer only adds a note."""
        self.install_grok()
        before = {p: p.read_bytes() if p.is_file() else None for p in self.grok.rglob("*")}
        output = self.check("grok")
        self.assertIn("[OK] fixture /dev/null\n", output)
        self.assertNotIn("inherited-pane", output)
        self.assertIn("Checked Grok TOML syntax and basic MCP fields", output)
        self.assertIn("public-only", output)
        source = ROOT / "scripts/../grok/hooks.json"
        self.assertIn(f"Grok hooks at {self.hooks} match {source}", output)
        self.assertNotIn("footer", output)
        self.assertEqual({p: p.read_bytes() if p.is_file() else None for p in self.grok.rglob("*")}, before)
        self.check("grok", "--profile", status=2)

        footer_note = f"[Note] The footer cannot show context use. It needs jq and an executable {self.footer}."
        (self.bin / "jq").unlink()
        self.assertIn(footer_note, self.check("grok"))
        (self.bin / "jq").symlink_to(shutil.which("jq"))
        self.footer.unlink()
        self.assertIn(footer_note, self.check("grok"))
        self.probe.write_text("#!/bin/sh\nexit 1\n")
        self.assertIn("Could not determine the Grok Build version", self.check("grok", status=1))
        self.probe.unlink()
        self.assertIn("grok is missing from PATH", self.check("grok", status=1))

        # A non-default home with spaces must drive both file checks.
        custom = self.home / "other home"
        self.grok.rename(custom)
        self.toml = custom / "config.toml"
        self.hooks = custom / "hooks/herdr-context.json"
        self.probe.write_text("#!/bin/sh\necho fixture\n")
        self.probe.chmod(0o700)
        env = {"GROK_HOME": str(custom)}
        self.assertIn(f"Grok hooks at {self.hooks} match", self.check("grok", **env))
        uv = self.bin / "uv"
        uv.write_text("#!/bin/sh\nexit 1\n")
        self.assertIn("Skipped TOML and MCP credential checks.", self.check("grok", **env))
        uv.write_text('#!/bin/sh\necho "$TEST_PYTHON"\n')
        self.toml.write_text("[broken")
        self.assertIn(f"Could not parse the Grok TOML or MCP settings in {self.toml}",
                      self.check("grok", status=1, **env))
        self.toml.unlink()
        self.assertIn(f"Missing or unreadable configuration file {self.toml}", self.check("grok", status=1, **env))
        shutil.copyfile(ROOT / "grok/config.toml", self.toml)
        stale = json.loads(self.hooks.read_text())["hooks"]
        self.hooks.write_text(json.dumps({"hooks": {k: stale[k] for k in ("PreCompact", "SessionStart")}}))
        mismatch = f"The Grok hooks at {self.hooks} are missing or differ from {source}."
        self.assertIn(mismatch, self.check("grok", status=1, **env))
        self.hooks.unlink()
        self.assertIn(mismatch, self.check("grok", status=1, **env))
        shutil.copyfile(ROOT / "grok/hooks.json", self.hooks)
        (self.bin / "cmp").unlink()
        self.assertIn("cmp is missing from PATH, so the Grok hooks could not be compared",
                      self.check("grok", status=1, **env))

        # Even when multiple items are wrong, report each one.
        link = self.bin / "check-env.zsh"
        link.symlink_to(ROOT / "scripts/check-env.zsh")
        self.probe.unlink()
        output = self.check("grok", checker=link, status=1)
        self.assertIn("grok is missing from PATH", output)
        self.assertIn(f"Missing or unreadable Grok checker companion {self.bin}/check-grok-config.py.", output)
        self.assertIn(f"Missing or unreadable configuration file {self.grok}/config.toml", output)
        self.assertIn(footer_note, output)

    def test_grok_servers(self):
        """Inspect values recursively and distinguish Grok references from helper shell syntax."""
        self.install_grok()
        server = '[mcp_servers.test]\nurl="https://example.invalid"\n'
        self.toml.write_text(server + 'bearer_token_env_var="TOKEN"\n')
        self.assertIn("TOKEN is unset", self.check("grok", status=1))
        self.assertIn("TOKEN is exported", self.check("grok", TOKEN="private-fixture"))
        self.toml.write_text('disabled_mcp_servers=["test"]\n' + server +
                             'bearer_token_env_var="TOKEN"\n[mcp_servers.other]\n'
                             'enabled=false\ncommand="unused"\nargs=["${TOKEN}"]\n')
        self.assertNotIn("TOKEN", self.check("grok"))
        self.toml.write_text(server + 'bearer_token_env_var="TOKEN"\nbearer_token_file="${DIR}/key"\n')
        output = self.check("grok", status=1)
        self.assertIn("DIR is unset", output)
        self.assertNotIn("TOKEN", output)
        self.check("grok", DIR="private-fixture")
        self.toml.write_text(server + 'headers_helper="${TOOLS}/mint ${DIR%/} ${?FORGED}"\n')
        self.assertIn("TOOLS is unset", self.check("grok", status=1))
        self.check("grok", TOOLS="private-fixture")
        self.toml.write_text(server + 'extra=[{nested=["${NESTED}${NESTED}", "${OTHER:-fallback}"]}]\n')
        self.assertEqual(self.check("grok", status=1).count("NESTED is unset"), 1)
        self.check("grok", NESTED="private-fixture")

        public = '[mcp_servers.context7]\nurl="https://example.invalid"\nheaders={key="${CONTEXT7_API_KEY:-}"}\n'
        for extra in ('headers_helper="${CONTEXT7_API_KEY}"', server + 'bearer_token_env_var="CONTEXT7_API_KEY"'):
            self.toml.write_text(public + extra)
            output = self.check("grok", status=1)
            self.assertIn("CONTEXT7_API_KEY is unset", output)
            self.assertNotIn("public-only", output)
        self.toml.write_text(server + 'headers={key="${CONTEXT7_API_KEY:-}"}\n')
        self.assertNotIn("CONTEXT7_API_KEY", self.check("grok"))

        # Direct invocation catches output the shell would otherwise discard on failure.
        for name in ("?FORGED", "FORGED\n", "KEY\nFORGED"):
            with self.subTest(name=name):
                self.toml.write_text(public + server + f"bearer_token_env_var={json.dumps(name)}\n")
                self.assertIn("Could not parse", self.check("grok", status=1))
                result = subprocess.run([sys.executable, "-IB", ROOT / "scripts/check-grok-config.py", self.toml],
                                        capture_output=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", b""))

    def test_grok_invalid_fields(self):
        """Even disabled servers need valid shapes, e.g. an array of strings for args."""
        self.install_grok()
        for fields in ("", 'command=" "', 'url=""', 'url="url"\ncommand="cmd"', "url=42",
                       'command="cmd"\nenabled="false"', 'command="cmd"\nargs=[1]',
                       'command="cmd"\nenv={a=1}', 'url="url"\nheaders=["bad"]',
                       'url="url"\nbearer_token_env_var=7', 'url="url"\nbearer_token_env_var="?FORGED"'):
            with self.subTest(fields=fields):
                self.toml.write_text('disabled_mcp_servers=["test"]\n[mcp_servers.test]\n' + fields)
                self.assertIn("Could not parse", self.check("grok", status=1))

    def test_probes(self):
        """Check the pane in the parent while isolating both version subprocesses."""
        for cli in ("codex", "claude"):
            with self.subTest(cli=cli):
                output = self.check(cli)
                self.assertIn("Detected the current Herdr terminal", output)
                self.assertNotIn("inherited-pane", output)
        self.helper.write_text("stale")
        self.assertIn("is stale", self.check("codex", status=1))
        self.check("codex", "--profile", status=2)

    def test_transports(self):
        """Only nonblank endpoints and commands pass, including Claude's implicit stdio."""
        for value in ("", " \t ", "valid"):
            status = 0 if value == "valid" else 1
            for field in ("command", "url"):
                with self.subTest(field=field, value=value):
                    self.config.write_text(f"[mcp_servers.test]\n{field} = {json.dumps(value)}\n")
                    self.check("codex", status=status)
            for kind in (None, "stdio", "http", "sse", "streamable-http", "ws"):
                with self.subTest(kind=kind, value=value):
                    server = {"command" if kind in (None, "stdio") else "url": value}
                    if kind:
                        server["type"] = kind
                    self.mcp.write_text(json.dumps({"mcpServers": {"test": server}}))
                    self.check("claude", status=status)

    def test_credentials(self):
        """Only the template's public stdio reference may omit its forwarded key."""
        shutil.copyfile(ROOT / "codex/config.toml", self.config)
        key = "CONTEXT7_API_KEY"
        with self.subTest(access="public"):
            self.assertIn("public-only", self.check("codex"))
        self.assertIn("exported and nonempty", self.check("codex", CONTEXT7_API_KEY="private-fixture"))
        profile = self.config.with_name("work.config.toml")
        work = ("codex", "--profile", "work")
        profile.write_text("[mcp_servers.context7]\nenabled = false\n")
        self.assertNotIn(key, self.check(*work))
        shutil.copyfile(ROOT / "codex/work.config.toml", profile)
        self.assertIn("GITLAB_PERSONAL_ACCESS_TOKEN is unset", self.check(*work, status=1))
        for entry in ('command="other"\nenv_vars=["CONTEXT7_API_KEY"]',
                      'url="https://example.invalid"\nbearer_token_env_var="CONTEXT7_API_KEY"'):
            profile.write_text("[mcp_servers.other]\n" + entry)
            self.assertIn(key + " is unset", self.check(*work, status=1))
        for override in ('args=["other"]', 'command="other"'):
            profile.write_text("[mcp_servers.context7]\n" + override)
            self.assertIn(key + " is unset", self.check(*work, status=1))
        profile.write_text('[mcp_servers.context7]\nenv_vars=["?CONTEXT7_API_KEY"]\n')
        self.assertIn("Could not parse", self.check(*work, status=1))
        self.mcp.write_text(json.dumps({"mcpServers": {"context7": {
            "type": "http", "url": "https://example.invalid", "headers": {key: "${CONTEXT7_API_KEY}"}
        }}}))
        self.assertIn(key + " is unset", self.check("claude", status=1))


if __name__ == "__main__":
    unittest.main()

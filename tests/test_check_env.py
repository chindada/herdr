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
    """Exercise the shell and both parsers together, including profile overlays."""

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

    def check(self, *args, status=0, **exports):
        """Limit child exports and check both streams, e.g. a keyed public lookup."""
        env = dict(HOME=str(self.home), PATH=str(self.bin), TEST_PYTHON=sys.executable,
                   HC_TERMINAL_ID="t7", **exports)
        result = subprocess.run(["/bin/sh", ROOT / "scripts/check-env.zsh", *args],
                                cwd=self.home, env=env, capture_output=True, text=True)
        output = result.stdout + result.stderr
        self.assertNotIn("private-fixture", output)
        self.assertEqual(result.returncode, status, output)
        return output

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

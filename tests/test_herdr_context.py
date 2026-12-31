"""Exercise the checkpoint CLI in scratch, including two Cores sharing t7."""

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ("PostToolUse", "PostToolUseFailure")


class Checkpoints(unittest.TestCase):
    """Run real hooks against isolated files and a fake Core, e.g. save codex."""

    def setUp(self):
        """Redirect state and install the scratch helper for real hooks, e.g. PostCompact."""
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.sub = self.root / "sub"
        self.sub.mkdir()
        # Minimal Git discovery fixture so sub/ and its parent share one checkout.
        for name in ("objects", "refs"):
            (self.root / ".git" / name).mkdir(parents=True)
        (self.root / ".git/HEAD").write_text("ref: refs/heads/main\n")
        (self.root / "git").symlink_to(shutil.which("git"))
        hc = self.root / "hc"
        hc.write_text("""#!/bin/sh
case "$1" in
  get) printf '{"address":"%s","state":"live","labels":{"herdr.space":"test"},
        "foreground":{"cwd":"%s"},"status":{"app":"%s","state":"%s"}}' \
        "$4" "$HOME" "${TEST_APP:-codex}" "${TEST_STATE:-idle}" ;;
  keys) echo "$*" >> "$HOME/keys" ;;
  *) exit 1 ;;
esac
""")
        hc.chmod(0o700)
        self.helper = self.root / ".local/bin/herdr-context"
        self.helper.parent.mkdir(parents=True)
        source = (ROOT / "scripts/herdr-context.cjs").read_text()
        fixed = 'join("/tmp", `herdr-context-${process.getuid()}`)'
        self.assertEqual(source.count(fixed), 1)
        self.helper.write_text(source.replace(fixed, 'join(process.env.HOME, "state")'))
        self.helper.chmod(0o700)
        (self.root / "node").symlink_to(shutil.which("node"))
        self.hooks = json.loads((ROOT / "grok/hooks.json").read_text())["hooks"]
        self.spec = (ROOT / "docs/superpowers/specs/0014-grok-lead.md").read_text()
        self.load_text, self.rebuild, self.refusal, self.recovery = re.findall(
            r"```text\n(.*?)\n```", self.spec, re.S)[:4]
        self.marker = self.root / "state/compacted--t7"

    def invoke(self, core, action, session="same", note="", expected=0, pane="t7", error=None, **exports):
        """Run the CLI with a chosen pane and peer status, e.g. TEST_APP="grok"."""
        env = dict(HOME=str(self.root), PATH=str(self.root), HC_TERMINAL_ID=pane, **exports)
        if core:
            env["HC_SESSION"] = core
        if action == "compact t7":
            env["HC_TERMINAL_ID"] = "t8"
        if action.startswith(("start", "save")):
            note = json.dumps(dict(hook_event_name="PreCompact" if action.startswith("save") else "SessionStart",
                                   session_id=session, cwd=str(self.root),
                                   source="compact" if action == "start compact" else "startup"))
        args = ["start"] if action == "start compact" else action.split()
        result = subprocess.run([shutil.which("node"), self.helper, *args], cwd=self.sub,
                                env=env, input=note, text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, result.stderr)
        if error is not None:
            self.assertEqual(result.stderr, f"herdr-context: {error}\n")
        return result.stdout

    def hook(self, event, core="", pane="t7", session="same", text=None, expected=0, **fields):
        """Run the shipped shell command and require silence or the exact event reply.

        Only the state directory moves. For example, a failure on A must return
        PostToolUseFailure even if the tool ran outside the checkout.
        """
        command = self.hooks[event][0]["hooks"][0]["command"]
        if event in RESULTS:
            self.assertEqual(command.count("/tmp/herdr-context-$(id -u)"), 1)
        command = command.replace("/tmp/herdr-context-$(id -u)", "$HOME/state")
        env = dict(HOME=str(self.root), PATH=f"{self.root}:/usr/bin:/bin")
        if pane:
            env["HC_TERMINAL_ID"] = pane
        if core:
            env["HC_SESSION"] = core
        payload = dict(hook_event_name=event, session_id=session, **fields)
        if event in ("SessionStart", "PreCompact"):
            payload.setdefault("cwd", str(self.root))
        result = subprocess.run(["/bin/sh", "-c", command], cwd=self.sub, env=env,
                                input=json.dumps(payload), capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr)
        if not expected:
            self.assertEqual(result.stderr, "")
        if text is None:
            self.assertEqual(result.stdout, "")
        else:
            self.assertEqual(json.loads(result.stdout), {"hookSpecificOutput": {
                "hookEventName": event, "additionalContext": text}})

    def state_path(self, *parts):
        """Recreate a private file key to simulate a fault, e.g. a stale owner."""
        encoded = json.dumps(parts, separators=(",", ":"), ensure_ascii=False).encode()
        return self.root / "state" / hashlib.sha256(encoded).hexdigest()

    def test_hooks_file(self):
        """Compare the ordered hooks with the spec, e.g. both results use its second block."""
        self.assertEqual(list(self.hooks), ["PreCompact", "SessionStart", "PostCompact", *RESULTS])
        compacted, remind = re.findall(r"```sh\n(.*?)\n```", self.spec, re.S)[:2]
        for event, groups in self.hooks.items():
            command = groups[0]["hooks"][0]["command"]
            if event in RESULTS:
                self.assertEqual(command, remind)
            elif event == "PostCompact":
                self.assertEqual(command, compacted)
            self.assertEqual(groups, [{"hooks": [{"type": "command", "command": command, "timeout": 5}]}])
            self.hook(event, pane="")
        self.assertFalse((self.root / "state").exists())

    def test_reminder(self):
        """Only completion starts repeated reminders, even with a relative tool cwd."""
        self.hook("SessionStart", source="startup")
        self.assertEqual(self.invoke("", "record", note="latest"), "")
        for event in RESULTS:
            self.hook(event)
        self.hook("PreCompact")
        for event in RESULTS:
            self.hook(event)
        self.hook("PostCompact", cwd="sub", trigger="manual")
        self.assertEqual(self.marker.read_bytes(), b"")
        self.assertEqual(self.marker.stat().st_mode & 0o777, 0o600)
        for event in RESULTS * 2:
            self.hook(event, cwd="sub", text=self.load_text)
        self.assertEqual(self.invoke("", "load"), "Task checkpoint data:\nlatest\n")
        self.assertFalse(self.marker.exists())
        for event in RESULTS:
            self.hook(event)

    def test_failed_tools(self):
        """Start with an MCP failure, then repeat through a shell error and success."""
        self.hook("SessionStart")
        self.invoke("", "record", note="before errors")
        self.hook("PostCompact", trigger="auto")
        for error in ("MCP error", "dispatch failed"):
            self.hook("PostToolUseFailure", tool_name="mcp__example", error=error, text=self.load_text)
        for code in (1, 0):
            self.hook("PostToolUse", tool_name="shell", tool_response={"exit_code": code}, text=self.load_text)

    def test_unread_note(self):
        """A premature record must leave every file intact, including the unread note."""
        self.hook("SessionStart")
        self.invoke("", "record", note="old")
        self.hook("PostCompact")
        before = {p: p.read_bytes() for p in self.marker.parent.iterdir()}
        self.assertEqual(self.invoke("", "record", note="new", expected=1, error=self.refusal), "")
        self.assertEqual({p: p.read_bytes() for p in self.marker.parent.iterdir()}, before)
        self.hook("PostToolUse", text=self.load_text)
        self.assertEqual(self.invoke("", "load"), "Task checkpoint data:\nold\n")

    def test_completion_saves(self):
        """Skip the second save, then block its destination to exercise both outcomes."""
        self.hook("SessionStart")
        self.invoke("", "record", note="old")
        self.hook("PreCompact")
        self.invoke("", "record", note="new")
        self.hook("PostCompact")
        self.hook("PostCompact")
        self.hook("PostToolUse", text=self.load_text)
        self.assertEqual(self.invoke("", "load"), "Task checkpoint data:\nnew\n")
        saved = self.state_path("t7", str(self.root), "same")
        saved.unlink()
        saved.mkdir()
        self.hook("PostCompact", expected=1)
        self.assertTrue(self.marker.exists())
        self.hook("PostToolUseFailure", text=self.rebuild)

    def test_no_note(self):
        """An allowed record explains recovery even as the first tool after compaction."""
        for first in (False, True):
            with self.subTest(record_first=first):
                self.hook("SessionStart")
                self.hook("PostCompact")
                if not first:
                    for event in RESULTS:
                        self.hook(event, text=self.rebuild)
                    self.invoke("", "load", expected=1)
                    self.invoke("", "record", note="  ", expected=1)
                    self.assertTrue(self.marker.exists())
                    self.hook("PostToolUseFailure", text=self.rebuild)
                self.assertEqual(self.invoke("", "record", note="rebuilt"), self.recovery + "\n")
                self.assertFalse(self.marker.exists())
                for event in RESULTS:
                    self.hook(event)

    def test_pointer_mismatch(self):
        """A stale pointer must not let a saved note block the default Core's recovery."""
        for core in ("", "A"):
            self.hook("SessionStart", core)
            self.invoke(core, "record", note="old")
            self.hook("PostCompact", core)
            pointer = self.state_path("active", core, "t7") if core else self.state_path("active", "t7")
            pointer.write_text(json.dumps(dict(session="other", checkout=str(self.root))))
            self.invoke(core, "load", expected=1)
            if core:
                self.invoke(core, "record", note="new", expected=1)
            else:
                self.assertEqual(self.invoke(core, "record", note="new"), self.recovery + "\n")

    def test_strangers(self):
        """Reject stale or child events both before and after a real marker exists."""
        self.hook("SessionStart")
        strangers = (dict(subagentType="worker"), dict(agent_type="worker"), dict(session="other"))
        for fields in strangers:
            self.hook("PostCompact", **fields)
            self.assertFalse(self.marker.exists())
        self.hook("PostCompact")
        for fields in strangers:
            for event in RESULTS:
                self.hook(event, **fields)
        self.hook("PostToolUse", text=self.rebuild)
        self.state_path("session", "t7", str(self.root)).write_text("other")
        self.hook("PostToolUse")
        self.hook("SessionStart", session="new")
        self.assertFalse(self.marker.exists())
        for event in RESULTS:
            self.hook(event, session="new")

    def test_isolation(self):
        """Reuse one session ID across panes and Cores, including A, a and shell syntax."""
        places = [(core, pane) for core in ("", "A", "a", "../x y/$(id)") for pane in ("t7", "t8")]
        for core, pane in places:
            self.hook("SessionStart", core, pane)
            self.invoke(core, "record", pane=pane, note=f"note-{core}-{pane}")
            self.hook("PreCompact", core, pane)
        for i, (core, pane) in enumerate(places):
            with self.subTest(core=core, pane=pane):
                self.hook("PostCompact", core, pane)
                digest = hashlib.sha256(core.encode()).hexdigest() if core else ""
                marker = self.marker.with_name(f"compacted-{digest}-{pane}")
                self.assertTrue(marker.exists())
                # Exercise the other pane on this Core and the same pane on the next Core.
                sibling = (core, "t8" if pane == "t7" else "t7")
                for other in (sibling, places[(i + 2) % len(places)]):
                    other_core, other_pane = other
                    note = f"note-{other_core}-{other_pane}"
                    self.hook("PostToolUse", *other)
                    self.assertIn(note, self.invoke(other_core, "load", pane=other_pane))
                    self.hook("SessionStart", *other)
                    self.assertEqual(self.invoke(other_core, "record", pane=other_pane, note=note), "")
                    self.hook("PreCompact", *other)
                self.hook("PostToolUseFailure", core, pane, text=self.load_text)
                self.assertIn(f"note-{core}-{pane}", self.invoke(core, "load", pane=pane))
                self.assertFalse(marker.exists())

    def test_no_node(self):
        """A failing helper detects even a silent Node invocation without a marker."""
        self.helper.write_text("#!/bin/sh\nexit 9\n")
        for core in ("", "review"):
            for event in RESULTS:
                self.hook(event, core)

    def test_compact_grok(self):
        """Only ready peers receive the literal /compact keys, e.g. t7 in state done."""
        self.invoke("", "start")
        self.invoke("", "record", note="ready")
        keys = self.root / "keys"
        for state in ("idle", "done"):
            self.invoke("", "compact t7", TEST_APP="grok", TEST_STATE=state)
            self.assertEqual(keys.read_text(), "keys -- t7 / c o m p a c t enter\n")
            keys.unlink()
        self.invoke("", "compact t7", TEST_APP="grok", TEST_STATE="working", expected=1)
        self.assertFalse(keys.exists())

    def test_interleaved(self):
        """Alternate writes and restores on A, B and default to catch t7 collisions."""
        for driver in ("codex", "claude"):
            for shared in (True, False):
                with self.subTest(driver=driver, shared=shared):
                    cores = ("A", "B", "")
                    ids = {c: "same" if shared else "id-" + c for c in cores}
                    for c in cores:
                        self.invoke(c, "start", ids[c])
                        self.invoke(c, "record", note="marker-" + c)
                    for c in cores:
                        self.assertEqual(self.invoke(c, "save " + driver, ids[c]), "")
                    for c in cores:
                        self.assertIn("herdr-context load", self.invoke(c, "start compact", ids[c]))
                        self.assertEqual(self.invoke(c, "load"), "Task checkpoint data:\nmarker-" + c + "\n")
                    self.invoke("A", "start", "new")
                    for c in ("B", ""):
                        self.assertIn("marker-" + c + "\n", self.invoke(c, "load"))

    def test_legacy(self):
        """Only the default Core may recover old shared files, even with A's old pointer."""
        state = self.root / "state"
        state.mkdir(mode=0o700)
        checkout = str(self.root)
        for parts, value in [
            (["session", "t7", checkout], "same"),
            (["t7", checkout, None], "legacy"),
            (["t7", checkout, "same"], "legacy"),
            (["active", "A", "t7"], json.dumps(dict(checkout=checkout, session="same"))),
        ]:
            encoded = json.dumps(parts, separators=(",", ":"), ensure_ascii=False).encode()
            key = hashlib.sha256(encoded).hexdigest()
            (state / key).write_text(value)
        original = {p: p.read_bytes() for p in state.iterdir()}
        self.assertIn("legacy", self.invoke("", "load"))
        for core in ("A", "B"):
            with self.subTest(core=core):
                self.invoke(core, "record", note="overwrite", expected=1)
                self.invoke(core, "load", expected=1)
                self.assertEqual(self.invoke(core, "start compact", expected=1), "")
                self.assertFalse(json.loads(self.invoke(core, "save codex"))["continue"])
                self.assertEqual(json.loads(self.invoke(core, "save claude"))["decision"], "block")
                self.invoke(core, "compact t7", expected=1)
        self.assertFalse((self.root / "keys").exists())
        self.assertEqual({p: p.read_bytes() for p in state.iterdir()}, original)
        self.invoke("A", "start")
        # A fresh start replaces A's pointer. The default session must still load.
        self.assertIn("legacy", self.invoke("", "load"))
        self.invoke("", "compact t7")
        self.assertIn("keys -- t7", (self.root / "keys").read_text())


if __name__ == "__main__":
    unittest.main()

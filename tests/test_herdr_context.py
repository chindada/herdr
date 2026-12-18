"""Exercise the checkpoint CLI in scratch, including two Cores sharing t7."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class Checkpoints(unittest.TestCase):
    """Run real hooks against isolated files and a fake Core, e.g. save codex."""

    def setUp(self):
        """Redirect only the helper's state root and limit PATH to Git and a fake hc."""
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
        "foreground":{"cwd":"%s"},"status":{"app":"codex","state":"idle"}}' "$4" "$HOME" ;;
  keys) echo "$*" >> "$HOME/keys" ;;
  *) exit 1 ;;
esac
""")
        hc.chmod(0o700)
        self.helper = self.root / "helper.cjs"
        source = (Path(__file__).resolve().parents[1] / "scripts/herdr-context.cjs").read_text()
        fixed = 'join("/tmp", `herdr-context-${process.getuid()}`)'
        self.assertEqual(source.count(fixed), 1)
        self.helper.write_text(source.replace(fixed, 'join(process.env.HOME, "state")'))

    def invoke(self, core, action, session="same", note="", expected=0):
        """Feed the real CLI a note or hook event, e.g. a compact-source start on A."""
        env = dict(HOME=str(self.root), PATH=str(self.root), HC_TERMINAL_ID="t7")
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
        return result.stdout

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

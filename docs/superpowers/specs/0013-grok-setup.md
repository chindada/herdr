# Set up Grok Build from this repository

Add a `grok/` folder that does for Grok Build what
[codex/](../../../codex/README.md) and [claude/](../../../claude/README.md)
do for theirs. A person can install, configure, sign in to and verify Grok
in a Herdr pane from this repository.

## Scope

Create `grok/README.md`, `grok/config.toml` and `grok/hooks.json`. Add one
entry to the [root README](../../../README.md#quick-start). Change nothing
else, including HERDR.md, prompts, scripts, tests, the other setup folders
and the reader's own `~/.grok`. Using Grok as a team lead or member is out
of scope.

Facts below were checked against Grok Build 2.0.31. File names such as
`10-hooks.md` refer to its installed guide in `~/.grok/docs/user-guide`.

## Files

### grok/config.toml

```toml
[mcp_servers.context7]
url = "https://mcp.context7.com/mcp"
headers = { CONTEXT7_API_KEY = "${CONTEXT7_API_KEY:-}" }

[ui.status_line]
type = "command"
command = "~/.claude/herdr-statusline.sh"

# Herdr's Claude Code hooks use a field Grok reports as an error.
# hooks/herdr-context.json replaces them.
[compat.claude]
hooks = false
```

Grok expands `${VAR}` and `${VAR:-default}` in `headers` (`07-mcp-servers.md`).
The empty default keeps public access working without a key. HTTP avoids an
`npx` download at startup and matches the Claude Code registration.

### grok/hooks.json

```json
{
  "hooks": {
    "PreCompact": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "if [ -n \"${HC_TERMINAL_ID:-}\" ]; then { \"$HOME/.local/bin/herdr-context\" save claude || echo 'The Herdr checkpoint helper is missing or failed.'; } | { ! grep . >&2; }; fi",
            "timeout": 5
          }
        ]
      }
    ],
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "if [ -n \"${HC_TERMINAL_ID:-}\" ]; then \"$HOME/.local/bin/herdr-context\" start; fi",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

- **No `onFailure`.** Grok supports it only on events that can block and
  ignores it on `PreCompact` with a logged warning. `statusMessage` is a
  load error (`10-hooks.md`, Key Fields and Unsupported Handler Fields).
- **Driver `claude`.** Grok sends Claude Code's event names and snake_case
  fields. It ignores the reply from either driver on `PreCompact`.
- **Save failure.** Without a note the helper prints a reason and exits 0.
  Grok discards that output, so the command sends it to stderr and exits 1.
- **No shell variables of its own.** Grok fills set variables when it loads
  the hook and can refuse unresolved ones. It leaves `${VAR:-}` to the shell
  ([custom hooks reference][custom-hooks]).

### grok/README.md

Follow the existing guides' tone, links and create-only-if-missing snippets.
Honor `GROK_HOME` (default `~/.grok`).

1. **Installation and sign-in.** Link the shared prerequisites. Give the
   xAI installer, `grok --version`, browser sign-in on first launch and
   `grok login --device-auth` for a pane without a browser.
2. **Configuration.** Install `config.toml` or back up Grok's existing file
   and merge the three tables.
3. **MCP servers and credentials.** Default to Context7 alone. Offer the
   blocks below. For GitHub, [install `github-mcp-server`][github-install]
   and check `command -v github-mcp-server`. Keep secrets out of files and
   `args`. Use variable references in `headers` or `env`. Never run
   `grok mcp list --json` with tokens exported. It prints expanded values.
4. **Plugins.** Run `grok plugin marketplace add xai-org/plugin-marketplace`,
   then `grok plugin install superpowers@xai-official --trust`. Say what
   `--trust` grants. The plugin's own `SessionStart` hook causes one load
   error for `shell`. Pressing Space on it in `/hooks` turns it off and
   keeps the skills.
5. **Context checkpoints.** Link the
   [shared helper](../../../HERDR.md#context-checkpoints). Install
   `hooks.json` as `hooks/herdr-context.json` under the Grok home. Review
   the project's Grok, Claude and MCP files before granting folder trust or
   exporting tokens. Trust enables personal hooks and the project's MCP and
   LSP servers, hooks, instructions and skills (`10-hooks.md`). A project
   server with the same name replaces your whole definition, including
   `--read-only` (`07-mcp-servers.md`). Confirm both native hooks are
   enabled in `/hooks` and start fresh if either came later.
   Record early, run `/compact` before the threshold and compare
   `herdr-context load` with the current task after every compaction.
6. **Status line.** Install the
   [shared script](../../../claude/README.md#status-line) only if missing.
   Review local edits before a separate update. It needs `jq` and works
   without Claude Code. Restart Grok after changes.
7. **Verification and launch.** In the target checkout, review the sources
   under Permissions in `grok inspect` before first use. Run
   `grok --no-leader`, trust only a reviewed folder and exit. Before exporting
   tokens, recheck trust and permissions. Verify active sources with
   `grok inspect --json` (`mcpServers[].source.path`) and arguments with
   plain `grok mcp list`. For GitHub require `--read-only`. For GitLab
   require `GITLAB_PERMISSION_MODE = "readonly"` in the active source.
   Only then use hidden `read -rs` prompts, export in that pane, run
   `grok mcp doctor` and relaunch with `grok --no-leader`. Check `/mcps`
   and call one read-only tool per needed server.
8. **Known limits.** Cover the limits below once, where they apply.

```toml
[mcp_servers.github]
command = "github-mcp-server"
args = ["stdio", "--read-only"]
env = { GITHUB_PERSONAL_ACCESS_TOKEN = "${GITHUB_PERSONAL_ACCESS_TOKEN}" }

[mcp_servers.gitlab]
command = "npx"
args = ["-y", "@zereight/mcp-gitlab"]

[mcp_servers.gitlab.env]
GITLAB_PERSONAL_ACCESS_TOKEN = "${GITLAB_PERSONAL_ACCESS_TOKEN}"
GITLAB_API_URL = "https://gitlab.com/api/v4"
GITLAB_PERMISSION_MODE = "readonly"

[mcp_servers.ios-simulator]
command = "npx"
args = ["-y", "ios-simulator-mcp"]
```

### README.md

Add this after the Claude Code entry in Quick start:

```markdown
- [Set up Grok Build](grok/README.md) to use it on its own in a Herdr pane.
```

## Limits the guide must state

- **Teams.** Grok cannot lead or join a Herdr team. The team helper,
  environment checker and `herdr-context compact` require Codex or Claude
  Code. Teams need a hook that can block compaction.
- **Compaction.** Grok compacts at 85% by default (`04-slash-commands.md`).
  A failed save cannot stop it. The failure line can appear only with the
  plugins and hooks UI enabled (`10-hooks.md`). `SessionStart` does not fire
  after compaction. New and reopened sessions start without a note.
- **Status line.** Grok sends no five-hour quota. It ends background jobs
  when the script exits (`25-status-line.md`), so the script's optional
  Pixel HQ labels are not supported.
- **Hosted connectors.** After sign-in, account connectors work outside the
  server blocks in `config.toml`, so GitHub and GitLab read-only settings
  don't apply. Before using tools, press Space in `/mcps` to turn off unwanted
  connectors and restart Grok so the change takes effect.
- **Claude compatibility.** `hooks = false` stops Claude settings hooks in
  Grok, including your safety hooks. `[compat.claude]` leaves permission
  rules and `defaultMode` in effect. `bypassPermissions` can allow tools
  without asking (`22-permissions-and-safety.md`). Claude rules, skills and
  plugin hooks still load (`08-skills.md`). Grok looks for Claude MCP in
  `~/.claude.json`, which this repository's `CLAUDE_CONFIG_DIR` aliases skip.
- **One active top-level Grok session per Herdr pane.** A second session
  from the dashboard or a fork takes over the checkpoint and clears the
  live note in that checkout. Prefix nested runs like `grok -p` with
  `env -u HC_TERMINAL_ID`. Use `--no-leader` to keep the background service
  private to each pane. Sharing is untested with these hooks and xAI can
  enable it remotely (`26-config-reference.md`).

## Approaches

- **Chosen: a setup folder only.** It is useful now and states its limits.
- **Rejected for now: full team support in the same change.** The helpers,
  the guide and compaction protection each need their own design.
- **Rejected: relying on Claude compatibility.** It misses the MCP servers
  and ties Grok to a Claude Code installation.

## Acceptance

- Use temporary `GROK_HOME` and `HOME` with both templates and Herdr's
  `claude/settings.json` at `~/.claude/settings.json`. `grok inspect --json`
  must list Context7 and both native Herdr hooks enabled or awaiting trust.
  Both Claude hooks must be listed as disabled. Neither hook file may cause
  a load error. Removing the `[compat.claude]` table must fail this check.
- With a stub helper, `PreCompact` exits 0 silently after a save or outside
  Herdr. If the note is missing or the helper fails or is missing, it
  prints a reason to stderr and exits 1.
- Setup creates owner-only Grok config and hook files and an executable
  shared script. Rerunning setup preserves edits to all three.
- In one test pane, a Context7 lookup succeeds and the footer shows
  directory, branch, model and context. After `herdr-context record` with
  a unique marker and `/compact`, `herdr-context load` returns that note.
- In a fresh session there without a note, verify `SessionStart` initialized
  the session, `/compact` completed, Herdr's `PreCompact` reported the
  missing note and `herdr-context load` failed. With the plugins UI enabled,
  say in the guide whether the line appeared. Without proof mark visibility
  unverified.
- Verification exposes no credentials and rejects a same-name override
  dropping either read-only setting. Cover every limit and resolve all
  local links and anchors.
- Only the three new files and the root README differ from the base, plus
  this specification.

[custom-hooks]: https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/custom-hooks.md
[github-install]: https://formulae.brew.sh/formula/github-mcp-server

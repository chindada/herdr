# Set up the Grok Build environment

Complete the [shared prerequisites](../README.md#prerequisites). Run setup
commands that read local templates from the Herdr source checkout. Run
[verification and launch](#verification-and-launch) in the target pane.

Grok Build works on its own in a Herdr pane, or it
[leads a Herdr team](#lead-a-herdr-team). It never joins a team as a member.
This guide was checked with Grok Build 2.0.31 (public 1.0.122).

## Installation and sign-in

```zsh
curl -fsSL https://x.ai/cli/install.sh | bash
grok --version
```

The installer may update `~/.zshrc`. If your shell can't find `grok`, open a
new terminal and run `grok --version` again.

Grok uses `~/.grok` by default. To use a different folder, export its absolute
path before signing in or setting up Grok, for example
`export GROK_HOME="$HOME/.grok-work"`. Repeat this in every shell where you
sign in, configure, inspect or launch Grok, including the target pane.

The first launch opens your browser to sign in. Finish the setup sections
below before that launch. For a pane without a browser, sign in with
`grok login --device-auth` instead.

## Configuration

The [base configuration](config.toml) contains three tables:

- `[mcp_servers.context7]` registers Context7.
- `[ui.status_line]` runs the shared [status line](#status-line) script.
- `[compat.claude]` stops Grok from running the hooks in Claude Code settings
  files. Herdr's Claude Code hooks use a field that Grok reports as an error.
  The [checkpoint hooks](#context-checkpoints) below replace them.

The installer creates `~/.grok/config.toml` with a `[cli]` table. Back up
`config.toml` in your chosen Grok home and merge the three tables by hand.
If the file contains only `[cli]`, append the whole template.

Use this command only if `config.toml` is missing. It silently skips an
existing file.

```zsh
(
  set -e
  grok_home="${GROK_HOME:-$HOME/.grok}"
  mkdir -p "$grok_home"
  if [[ ! -e "$grok_home/config.toml" ]]; then
    (
      umask 077
      set -C
      cat < grok/config.toml > "$grok_home/config.toml"
    )
  fi
)
```

Run `grok inspect` and check that it lists `context7` and marks any hooks
from Claude Code settings as disabled.

## MCP servers and credentials

Context7 is the only server in the base configuration. It works without a
key, and `CONTEXT7_API_KEY` is used when it is set.

Add only the servers you need from this block to your `config.toml`.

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

- **GitHub** needs the [`github-mcp-server`][github-install] command. Check it
  with `command -v github-mcp-server`. `--read-only` limits it to reading.
- **GitLab** runs through `npx`. `GITLAB_PERMISSION_MODE` limits it to
  reading. For self-managed GitLab, set `GITLAB_API_URL` to your API endpoint.
- **iOS Simulator** runs through `npx` and needs no credentials.

After sign-in, your account may offer hosted connectors such as GitLab or
Gmail. They work outside the server blocks in `config.toml`, so the read-only
settings for GitHub and GitLab don't apply to them.

Keep tokens out of configuration files and `args`. Use `${VAR}` references in
`env` or `headers`, as above, and [export the values](#5-export-credentials)
in the pane that will launch Grok. Never run `grok mcp list --json` while
tokens are exported. It prints their values.

## Plugins

Install Superpowers from xAI's marketplace.

```zsh
grok plugin marketplace add xai-org/plugin-marketplace
grok plugin install superpowers@xai-official --trust
```

`--trust` lets the plugin run its hooks, MCP servers and skills with your
privileges, so use it only for plugins you trust.

The plugin's own `SessionStart` hook shows one load error for `shell`. To
turn that hook off and keep the skills, select it in `/hooks` and press
Space.

## Context checkpoints

At the root of the Herdr source checkout, run `herdr_source="$(pwd -P)"` to
save its absolute path. In the same shell, install the
[shared helper](../HERDR.md#context-checkpoints), then the five
[checkpoint hooks](hooks.json). This command creates the hook file only if
it is missing.

```zsh
(
  set -e
  hooks_dir="${GROK_HOME:-$HOME/.grok}/hooks"
  mkdir -p "$hooks_dir"
  if [[ ! -e "$hooks_dir/herdr-context.json" ]]; then
    (
      umask 077
      set -C
      cat < grok/hooks.json > "$hooks_dir/herdr-context.json"
    )
  fi
)
```

If the hook file already exists, update it together with the shared helper.
The new hooks need the current helper. First move any hooks of your own to
another file in that folder, because `install` replaces the whole file.

```zsh
hooks_file="${GROK_HOME:-$HOME/.grok}/hooks/herdr-context.json"
diff "$hooks_file" grok/hooks.json
install -m 600 grok/hooks.json "$hooks_file"
```

Then start a fresh Grok session.

| Hook | What it does |
| --- | --- |
| `PreCompact` | Saves your note before a compaction |
| `SessionStart` | Ties the pane and checkout to the new session and clears an old note |
| `PostCompact` | Saves the note again and marks the session as compacted |
| `PostToolUse` and `PostToolUseFailure` | While that mark exists, add a reminder to each tool result |

The hooks run only in a trusted folder. The
[launch steps](#verification-and-launch) cover the review that comes first. If
the folder became trusted or a hook was added after your session began, start
a fresh session.

In each session:

1. Record the task early with `herdr-context record`, and update the note as
   the work changes. New and reopened sessions start without a note.
2. Run `/compact` yourself while there is still room. Grok's guide says that it
   compacts on its own at 85% of the context window. Grok Build 2.0.31 already
   did so at about 80% of a 500k window. Setting
   `auto_compact_threshold_percent` to 10 under `[session]` had no effect.
3. Run `herdr-context load` after every compaction, even without a reminder,
   and compare the note with your current task. If no note loads, rebuild the
   task from your own records before you record a new note. The reminder stops
   after a successful `load` or `record`.

Nothing can stop a compaction, not even a failed save. When a save fails, the
hook exits with an error, and Grok reports failed hooks as one line in the
conversation. That needs the plugins and hooks interface, which
`disable_plugins = true` in `pager.toml` hides. In a check with Grok Build
2.0.31, this line appeared after `/compact` without a note. Still confirm each
save with `herdr-context load`.

Don't rely on the reminder alone. It comes with a tool result, so it cannot
stop the first call after a compaction. While the `PostCompact` mark exists,
`record` refuses to replace a saved note that `load` can still restore. A
failed `PostCompact` can leave no mark, and then you get neither.

## Status line

Grok uses the same [status line script](../claude/statusline.sh) as Claude
Code. It needs `jq`, but not Claude Code itself. This command installs the
script only if it is missing.

```zsh
(
  set -e
  if [[ ! -e "$HOME/.claude/herdr-statusline.sh" ]]; then
    mkdir -p "$HOME/.claude"
    install -m 755 claude/statusline.sh "$HOME/.claude/herdr-statusline.sh"
  fi
)
```

To update an installed script, first review any local edits with `diff`. Then
use the install command in the
[Claude Code guide](../claude/README.md#status-line). Restart Grok after
changing the script setting in `config.toml`.

The footer shows the project directory, Git branch, model and context use. It
adds the effort level when Grok reports it. Grok sends no five-hour quota. It
also ends background jobs when the script exits, so the script's optional
Pixel HQ labels are not supported.

## Verification and launch

Start at the root of the target checkout and follow the steps in order.

### 1. Check permissions

Run `grok inspect` and check every source listed under Permissions. Grok
applies the permission rules and `defaultMode` from your Claude Code settings,
and `[compat.claude]` does not turn them off. `bypassPermissions` there can
allow tools without asking. `hooks = false` also turns off your own Claude
safety hooks in Grok.

### 2. Review the project

List the files in the checkout root that can change how Grok behaves.

```zsh
cd -- "$(git rev-parse --show-toplevel)" &&
  print -rl -- (.grok|.claude|.cursor|.agents|.mcp.json|.cursorrules|Agents.md|AGENTS.md|AGENT.md|Claude.md|CLAUDE.md|CLAUDE.local.md)(N)
```

Review the project's settings, hooks, instructions and skills before granting
trust or exporting tokens. Read the files inside the listed directories too,
and check parent and nested folders for more.

Trusting a folder enables all of these, along with the project's MCP and LSP
servers. A project server with the same name as yours replaces your whole
definition, including `--read-only`.

### 3. Trust the folder

Launch Grok for the first time.

```zsh
grok --no-leader
```

Trust the folder only after that review, then leave with `/quit`.

`--no-leader` keeps this pane's background service private. `grok --help` does
not list the flag. Grok's installed guide describes it in
`26-config-reference.md`, under `features.shared_daemon`. xAI can turn
sharing on remotely, and sharing between panes is untested with these hooks.

### 4. Check the active servers

```zsh
grok inspect
grok inspect --json | jq -r '.mcpServers[] | "\(.name)\t\(.source.path)"'
grok mcp list
```

The first command shows whether the project is trusted and which permissions
apply now. The second prints the file each server comes from. The third prints
its arguments.

Check each server's source and arguments before exporting tokens.

- `context7`, and `github` or `gitlab` if you added them, must come from your
  own `config.toml`. Review any other project or plugin server in the list.
- `github` must have exactly the arguments `stdio --read-only`.
- `gitlab` must have exactly the arguments `-y @zereight/mcp-gitlab`, and the
  file named for it must set `GITLAB_PERMISSION_MODE = "readonly"`.

Stop if anything differs, and fix it before you continue.

### 5. Export credentials

Run only the commands for the servers you use. Your input stays hidden. The
values last for this terminal only.

```zsh
read -rs 'CONTEXT7_API_KEY?Context7 API key: ' && export CONTEXT7_API_KEY
read -rs 'GITHUB_PERSONAL_ACCESS_TOKEN?GitHub token: ' &&
  export GITHUB_PERSONAL_ACCESS_TOKEN
read -rs 'GITLAB_PERSONAL_ACCESS_TOKEN?GitLab token: ' &&
  export GITLAB_PERSONAL_ACCESS_TOKEN
```

The [Claude Code guide](../claude/README.md#4-mcp-credentials) links the page
where you create each token.

### 6. Check connections and launch

`grok mcp doctor` contacts every configured server. Then launch again with the
same flag. To lead a team, use the launch under
[Lead a Herdr team](#lead-a-herdr-team) instead, then do the checks below.

```zsh
grok mcp doctor
grok --no-leader
```

Before calling any tools, check which hosted connectors are on in `/mcps`.
Press Space to turn off any you don't want. A running session can keep using
them, so restart Grok with the same launch command after any change and
confirm they're off in `/mcps`.

Check that all five `herdr-context` hooks are on in `/hooks` and that your
servers are connected in `/mcps`. Call one read-only tool from each server
the task needs.

## Lead a Herdr team

Grok leads one fixed team: a coder and a reviewer each for Codex and Claude
Code. You need all three tools, so set up [Codex](../codex/README.md) and
[Claude Code](../claude/README.md) too.

Finish the setup above and steps 1 to 5 of
[Verification and launch](#verification-and-launch). A lead needs a trusted
folder, because the checkpoint hooks don't run without it. Then check the
environment from the root of the target checkout, with `herdr_source` set to
your Herdr source checkout.

```zsh
"$herdr_source/scripts/check-env.zsh" grok
```

It compares the installed hooks with the template. For MCP servers it reads
only your own `config.toml`, not project, managed or hosted servers.

Next, check the state of the hooks.

```zsh
env -u HC_TERMINAL_ID grok inspect --json | jq -r '.hooks[]
  | select(.target | contains("herdr-context"))
  | "\(.event) \(if .disabled then "disabled" elif .waitsForFolderTrust then "untrusted" else "ready" end) \(.source.path)"'
```

These five events must say `ready` and show the `hooks` folder of your Grok
home: `pre_compact`, `session_start`, `post_compact`, `post_tool_use` and
`post_tool_use_failure`. `untrusted` means that the folder still needs your
trust. Herdr hooks from your Claude Code settings should say `disabled`.

Launch the lead in the same pane.

```zsh
grok --no-leader --always-approve
```

> **Warning:** `--always-approve` skips ordinary permission prompts. `deny`
> rules still apply. `hooks = false` under `[compat.claude]` turns off your own
> Claude safety hooks, so they don't protect this session.

`ask` rules, hooks that ask, folder trust and sign-in can still stop Grok and
wait for your answer.

Before you paste anything, do the checks that follow the launch in
[step 6](#6-check-connections-and-launch), starting with the hosted connectors
in `/mcps`. With `--always-approve`, Grok can use a connector that is on
without asking you. If you turn one off, quit, launch again with both flags and
confirm in `/mcps` that it is off.

Paste the block from the [starter prompt](../prompts/grok-lead-mixed.md). Grok
checks its own setup first and holds all assignments until nothing is missing.
[Grok lead context](../HERDR.md#grok-lead-context) has the rules it follows
after a compaction.

After Grok's first reply, the [status line](#status-line) in the footer must
show `ctx` so the lead can check how much context it has used.

## Known limits

- **Teams.** Grok only leads, with one fixed roster. It is never a member,
  because a member needs a hook that can block compaction, and Grok has none.
  A Grok lead on Ubuntu or on a remote machine is untested.
- **Agent status.** `program_status = "off"` under `[ui.notifications]` hides
  Grok's status from Herdr. The team helper then refuses Grok as a lead.
- **One active top-level session per pane.** A second session from the
  dashboard or a fork takes over the pane's checkpoint and clears the note.
  Prefix nested runs such as `grok -p` with `env -u HC_TERMINAL_ID`.
- **Claude Code settings.** Grok still loads Claude rules, skills and plugin
  hooks. It looks for Claude's MCP servers in `~/.claude.json`, which this
  repository's `CLAUDE_CONFIG_DIR` aliases do not use.

[github-install]: https://formulae.brew.sh/formula/github-mcp-server

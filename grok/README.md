# Set up the Grok Build environment

Complete the [shared prerequisites](../README.md#prerequisites). Run setup
commands that read local templates from the Herdr source checkout. Run
[verification and launch](#verification-and-launch) in the target pane.

Grok Build works on its own in a Herdr pane. It cannot take part in a Herdr
team yet, as described under [Known limits](#known-limits). This guide was
checked with Grok Build 2.0.31 (public 1.0.122).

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
[shared helper](../HERDR.md#context-checkpoints), then the two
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

To update the hooks later, compare the installed file with the template and
replace it.

Both hooks run only in a trusted folder. The
[launch steps](#verification-and-launch) cover the review that comes first. If
the folder became trusted or a hook was added after your session began, start
a fresh session.

In each session:

1. Record the task early with `herdr-context record`, and update the note as
   the work changes. New and reopened sessions start without a note.
2. Run `/compact` yourself while there is still room. Grok compacts on its own
   at 85% of the context window by default.
3. Run `herdr-context load` after every compaction and compare the note with
   your current task. `SessionStart` does not fire after compaction, so
   nothing prompts the agent to do this.

A failed save cannot stop compaction. The hook then exits with an error, and
Grok reports failed hooks as one line in the conversation. That needs the
plugins and hooks interface, which `disable_plugins = true` in `pager.toml`
hides. In a check with Grok Build 2.0.31, this line appeared after
`/compact` without a note. Still confirm each save with `herdr-context load`.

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
same flag.

```zsh
grok mcp doctor
grok --no-leader
```

Before calling any tools, check which hosted connectors are on in `/mcps`.
Press Space to turn off any you don't want. A running session can keep using
them, so restart Grok with `grok --no-leader` after any change and confirm
they're off in `/mcps`.

Check that both `herdr-context` hooks are on in `/hooks` and that your servers
are connected in `/mcps`. Call one read-only tool from each server the task
needs.

## Known limits

- **Teams.** Grok cannot lead or join a Herdr team. The team helper, the
  environment checker and `herdr-context compact` accept only Codex and Claude
  Code. Teams also need a hook that can block compaction, which Grok does not
  offer.
- **One active top-level session per pane.** A second session from the
  dashboard or a fork takes over the pane's checkpoint and clears the note.
  Prefix nested runs such as `grok -p` with `env -u HC_TERMINAL_ID`.
- **Claude Code settings.** Grok still loads Claude rules, skills and plugin
  hooks. It looks for Claude's MCP servers in `~/.claude.json`, which this
  repository's `CLAUDE_CONFIG_DIR` aliases do not use.

[github-install]: https://formulae.brew.sh/formula/github-mcp-server

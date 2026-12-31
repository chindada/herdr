# Herdr development environment

This repository provides guides and configuration templates for running
agent teams in Herdr on macOS and Ubuntu. One lead coordinates Codex CLI
and Claude Code teammates in the same space to carry a user's request
through delivery.

## Quick start

- [Set up a Herdr team on Ubuntu](docs/ubuntu-team-setup.md).
- [Lead a team in Herdr](HERDR.md#starter-prompt) with a copyable starter prompt
  for a Codex, Claude or Grok lead.
- [Set up Codex](codex/README.md) for the base setup or an optional work profile.
- [Set up Claude Code](claude/README.md) for `claude` or `claude-k`.
- [Set up Grok Build](grok/README.md) to use it on its own or as a team lead.

On macOS, follow the steps below.

1. Clone this repository, or use your existing checkout. If Git is missing,
   install the [macOS Command Line Tools](#command-line-tools) first.

   ```zsh
   git clone https://github.com/chindada/herdr.git
   cd herdr
   ```

2. Install any missing [shared prerequisites](#prerequisites). Open a zsh
   pane in Herdr and change to the Herdr source checkout for template setup.
3. Follow the setup guide for each tool you will use to install, configure,
   and sign in. A Grok lead needs all three: Grok, Codex, and Claude Code.
   Export the MCP credentials you need in the pane that will run the
   tool. Each terminal started by `hc run` has its own environment.
   Install the [context checkpoint helper](HERDR.md#context-checkpoints)
   and enable its hooks for each CLI on the team.
4. In the launch pane, change to the target checkout and set `herdr_source`
   to the verified absolute path of the source checkout. Run the
   [environment check](#environment-check), then
   [launch from the same pane](HERDR.md#quick-start) and verify the required
   MCP connections.
5. Paste the matching starter prompt into the running lead's pane. For a
   Codex or Claude lead, edit the roster to authorize the roles and launch
   commands you want. A Grok lead's roster is fixed. The lead reuses
   compatible live members, creates missing members, and verifies READY
   and the requested layout. Paste it on its own to set up the team and
   leave it on standby, or append a task and follow
   [Specify and plan work](HERDR.md#specify-and-plan-work).

## Prerequisites

These prerequisites apply to macOS.

### Command Line Tools

If `xcode-select -p` cannot find the developer tools, install them and wait for
the macOS installer to finish.

```zsh
xcode-select -p >/dev/null 2>&1 || xcode-select --install
```

### Homebrew

If Homebrew is missing, run its installer in macOS Terminal.
[Homebrew installation guide][brew-install]

```zsh
/bin/bash -c "$(curl -fsSL \
  https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Follow the installer's next steps to put `brew` on your `PATH`. If a new Herdr
zsh terminal cannot find Homebrew, add the matching `brew shellenv` command to
`~/.zshrc` and run it in the current shell.

```zsh
if [[ -x /opt/homebrew/bin/brew ]]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [[ -x /usr/local/bin/brew ]]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi
```

### Git, Node.js, and uv

Install any missing tools. Node.js includes `npm` and `npx`. The environment
checker requires `uv` for every profile, and Codex uses `uvx` for Python MCP
servers.

```zsh
brew install git node uv
```

If global npm installs report a permissions error, set a user-owned prefix.
[npm permissions guide][npm-permissions]

```zsh
npm config set prefix "$HOME/.npm-global"
```

Add the npm binary directory and `~/.local/bin` to `~/.zshrc`. Run the same
command in the current shell to make the tools available immediately.

```zsh
export PATH="$(npm prefix -g)/bin:$HOME/.local/bin:$PATH"
```

### Herdr

On Apple Silicon, use the Herdr installer. On Intel Macs, follow the source
build instructions. [Herdr installation guide][herdr-install]

```zsh
curl -fsSL https://releases.herdr.dev/app/install.sh | sh
```

Open Herdr and start a zsh terminal. Confirm the tools are on its `PATH` and
`hc ls` lists your terminals. Run the launch checks from the target pane.

```zsh
command -v brew git node npm npx uv hc herdr-app
hc ls
```

## Environment check

From the target checkout in the Herdr pane where you will launch the tool,
use the verified absolute `herdr_source` path and run the command for your
actual profile. Confirm the subprocess environment if launching through a
different shell or wrapper. [Herdr launch rules](HERDR.md#launch-rules)

```zsh
"$herdr_source/scripts/check-env.zsh" codex
"$herdr_source/scripts/check-env.zsh" codex --profile work
"$herdr_source/scripts/check-env.zsh" claude
"$herdr_source/scripts/check-env.zsh" claude-k
"$herdr_source/scripts/check-env.zsh" grok
```

After the check passes, launch the tool in that pane and use `/mcp`, or
`/mcps` in Grok, to check its connections. Call one read-only tool from each
MCP server you plan to use to verify its credentials and permissions.

The check runs offline and reads configuration without modifying it. It checks
required commands, reports installed versions, and checks configuration paths.
In a Herdr pane, it also requires the executable context checkpoint helper at
`~/.local/bin/herdr-context`. Confirm the checkpoint hooks in each CLI with
`/hooks`.
It uses `CODEX_HOME` or the default path for Codex and `~/.claude` or
`~/.claude-k` for the selected Claude Code profile. Pass the same
`--profile NAME` you will use with Codex to check the combined base and
named user files. Full Codex configuration, including trusted project
settings, is checked separately by the tool's own commands.

For Grok, it uses `GROK_HOME` or `~/.grok` and requires the installed
checkpoint hooks to match [`grok/hooks.json`](grok/hooks.json). It reads only
your own `config.toml`, not project, managed or hosted servers.

The Codex and Grok checks first use `uv` to find an installed Python 3.11 or
later, then try `python3` on `PATH` if needed. The TOML parser requires
`tomllib`. The `uv` probe runs offline with downloads disabled and uses
temporary storage instead of the persistent cache. The Claude Code check uses
`jq` when available.

When the parser is available, the script checks configuration syntax, basic MCP
fields, and the local environment variables they reference. It reports only
credential names and their status. The [Codex template](codex/config.toml)
allows public-only Context7 access without `CONTEXT7_API_KEY`. Other required
references to that key still fail if it is missing. Set `enabled = false`
for any Codex MCP server you do not use.

Optional tool hints describe installation needs. Check each enabled server's
executable on the actual launch route, then verify authenticated access with
a read-only call when the task requires it.

Exit code `0` means the basic checks passed, `1` means a required item is missing
or invalid, and `2` means the command was used incorrectly. The script reports
optional items and skipped checks as notes.

[brew-install]: https://docs.brew.sh/Installation
[herdr-install]: https://github.com/herdrdev/herdr-app#install
[npm-permissions]: https://docs.npmjs.com/resolving-eacces-permissions-errors-when-installing-packages-globally/

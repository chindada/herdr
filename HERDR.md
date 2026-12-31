# Work in Herdr

Set up Herdr panes for a team whose lead takes a user request through
implementation, review, repair, and verification.

Use this file as the team's Herdr guide in any project. Give the team a
readable path or URL to the guide. Copying it into the project is optional.
Follow the target project's applicable rules alongside this guide. The Herdr
source repository's `AGENTS.md` and `CLAUDE.md` apply to that repository.

The manuals that ship with your Herdr version are the source of truth for
commands. Read both before you run anything here, and use
`hc <command> --help` and `herdr-app commands` for exact arguments.

```zsh
hc --skill
herdr-app --skill
```

## Quick start

Open the target project's Herdr space, focus the pane you will use, and set
its working directory to the project's checkout. Keep this directory for
agent launches and task work. Use the supplied guide path or URL if readable.
Then try a readable guide in the target or a known separate checkout, followed
by the [canonical GitHub copy](https://github.com/chindada/herdr/blob/main/HERDR.md).
Give each member a reference readable on its machine. Report a blocker if a
required member has no readable reference.

The optional profile guides and the environment and checkpoint helper
scripts live in the Herdr source repository. Resolve profile links relative
to that source or the guide URL. Resolve scripts independently of the guide
and target. For scripts you use, set `herdr_source` to the verified absolute
source checkout path on the machine running them. A URL-only guide works with
installed tools. Report missing checkpoint support for work that requires it.
Export only the credentials the agent needs, following the
[Claude Code guide](claude/README.md#4-mcp-credentials),
[Codex guide](codex/README.md#mcp-credentials) or
[Grok guide](grok/README.md#mcp-servers-and-credentials) if needed.

To check the launch environment, run the Herdr source script from the
target pane with `codex`, `claude`, `claude-k`, or `grok`. The check fails
when a required item such as `uv` is missing.

```zsh
"$herdr_source/scripts/check-env.zsh" codex
```

Launch the agent from the same pane. Codex needs `--no-daemon` in Herdr.
Without it, its commands run outside the terminal that `hc` manages. For
the team launch mode the user authorizes, start the lead with `--yolo`.

```zsh
codex --yolo --no-daemon
```

For an approval-based launch, omit `--yolo` to keep the configured sandbox
and approval policy.

```zsh
codex --no-daemon
```

For a named Codex profile, use the same profile for the offline check and
launch. Install the [work profile](codex/README.md#gitlab-work-profile) first
if this pane needs GitLab.

```zsh
"$herdr_source/scripts/check-env.zsh" codex --profile work
codex --no-daemon --profile work
```

Launch Claude Code with the configuration directory of the profile you
intend to use. The `claude` and `claude-k` aliases from the Claude Code guide
do the same.

```zsh
CLAUDE_CONFIG_DIR="$HOME/.claude" "$HOME/.local/bin/claude"
```

For a new `claude` or `claude-k` lead on a mixed or Claude-only team, the
user can opt in to an [automatic fallback for that launch](claude/README.md#3-configuration).
Declining keeps the normal launch above and manual recovery. Pasting a
starter cannot enable the fallback. Keep the running lead and check its
[actual protection](#claude-lead-context) during setup.

To lead from Grok, first follow
[Lead a Herdr team](grok/README.md#lead-a-herdr-team) in the Grok guide.
It covers setup, folder trust, what the second flag skips and the connector
check before you paste the starter prompt.

```zsh
grok --no-leader --always-approve
```

A running Grok can show another program name. A pane runs Grok if the same
`hc get` shows both of these:

- `foreground.name` is `grok` or `agent-host`, or starts with `grok-` or
  `agent-host-`.
- `status.app` is `grok`.

## Launch rules

A terminal started with `hc run` gets the Herdr Core's program environment
and explicit child overrides. The Core's `PATH` can differ from your shell's.
An absolute CLI path resolves the CLI itself. Its subprocesses use the child
environment. [Herdr Core launch source](https://github.com/herdrdev/herdr-core/blob/master/crates/herdr-core/src/api/run.rs)

Use team launch flags only with user authorization. For approval-based
launches, keep the configured permission mode.
Keep the running lead when provisioning members from its starter prompt.

For opted-in Claude telemetry, set `HERDR_STATUSLINE_LABELS=1` in the child
shell or pass it as an explicit nonsecret `env` argument to `hc run`. See
[Claude status line setup](claude/README.md#status-line) for label precedence
and quota reporting.

Keep credential values in the environment only. Never put them in command
arguments, `hc send` text, labels, files, or reports.

### Launch preflight

For each requested profile, record the target Herdr Core and machine,
checkout (`--cwd`), CLI executable, wrapper, nonsecret overrides, and
authorized CLI arguments. For Claude, include `CLAUDE_CONFIG_DIR` and any
`--settings` file. For Codex, include `CODEX_HOME` when set and the effective
default or named `--profile`. For a remote launch, use the same `--on <machine>`
for `hc exec` and `hc run`. Use checkout, executable, and profile paths
verified on that machine and keep the returned full address.

Check the executables for Claude's enabled or task-relevant LSP plugins and
MCP servers, such as `pyright-langserver`, `github-mcp-server`, and `npx`.
For Codex, check enabled MCP stdio commands and the Dart subprocess when
the profile uses Dart. For a plain local Core Dart probe, use
`hc exec --cwd "$project_dir" -- /bin/sh -c 'command -v dart'`.
Check credentials required by the selected profile and task from a child
process. Report variable names with `set` for exported, nonempty values or
`unset` otherwise. Check each enabled server's executable on the launch
route even if the offline checker labels the tool optional. Skip checks for
disabled tools and report optional gaps without blocking unrelated work.

Use `hc exec` on the planned machine, cwd, wrapper, and nonsecret overrides
for an initial non-PTY probe. When selecting a login wrapper or when startup
depends on the terminal, repeat the checks in a non-agent `hc run` PTY probe
on the same route and profile, or in the actual terminal before launching the
CLI. If the direct Core route lacks required items, choose a verified login
shell or set an explicit nonsecret child `PATH` and repeat the preflight.
Launch on the route that passes and verify `foreground.argv` and
`foreground.cwd` with `hc get` before accepting readiness for affected work.

If a required credential is still unset, report that capability as blocked
and use a prepared shell on the verified route. After the user enters the
credentials, check that each required variable is exported and nonempty
from a child of that same live shell, with the selected cwd, profile, wrapper,
and overrides. A fresh `hc exec` uses the Core environment. Launch the
authorized CLI from the verified shell and reuse the pane for the same role
and access.

Report the route, resolved executables, and credential status separately
from MCP connection and authentication results. Treat `codex mcp list` as
configuration inventory. Check MCP health with tool discovery or a
read-only call, and make a read-only call when the task depends on that
server. Require authenticated read-only access when the task needs it, such
as GitLab on Codex `work`. Report a keyless Context7 lookup as public access.

For a local launch, when the Herdr source scripts are available, the
source helper runs these checks for one profile after the
[target check](#record-the-facts). Without them, or for a remote or
guide-only launch, run the checks above by hand.

```zsh
node "$herdr_source/scripts/herdr-team.cjs" preflight --lead "$lead" \
  --cli codex --checkout "$project_dir" --space "$space_id" \
  --source "$herdr_source" --profile claude --statusline-labels
```

It runs the offline checker and a fixed probe through `hc exec` in the
checkout. If items are missing, it repeats both through the login wrapper,
then repeats them in a short non-agent `hc run --rm --no-notify` PTY probe.
Add `--pty` to require that PTY probe on the direct route too. Login startup
output is ignored, and only parsed facts are printed.

`--cli` names the lead's CLI: `codex`, `claude` or `grok`. `--profile` names
a member's profile, which is never Grok.

Options are typed and stay the same in every attempt. `--codex-profile`
selects the Codex profile and `--settings` the Claude settings file.
`--codex-home` sets `CODEX_HOME`; without it, an inherited `CODEX_HOME`
fails the route. `--path` sets the child `PATH`. `--statusline-labels` sets
`HERDR_STATUSLINE_LABELS=1`; without it, an inherited label opt-in fails the
route. Environment values are passed as `env` after the `herdr-member`
sentinel. `--require` and `--require-env` add task tools and credentials,
and enabled plugin placeholders such as `${API_KEY}` are required too.

`--login-shell` sets the shell for the login attempt as an absolute path.
The default is `/bin/zsh`. If your tools are set up only for Bash login
shells, as in the [Ubuntu guide](docs/ubuntu-team-setup.md#check-the-bare-core-and-the-selected-login-route),
pass `--login-shell /bin/bash`.

Exit 0 prints the verified route as JSON arrays: the wrapper, `cli_args`
such as `--profile work` or `--settings`, and environment `overrides`. It
also lists each checked credential as set, unset or public-only, without
values; the PTY probe must report the same statuses. The route omits role
flags. Add each role's authorized flags, such as `--yolo --no-daemon` or
`--dangerously-skip-permissions`, directly to the CLI. Exit 1 lists the
missing items and the next check. Preflight sees only the Core and login
routes. For credentials entered in a prepared shell, use the same-shell
recheck above instead of rerunning preflight. A timed-out probe is reported
by address and left alone. MCP connectivity, authentication, launch
authorization and post-launch `hc get` checks stay separate.

## Three levels of verification

Each level proves more and touches more. Use the lowest one that answers your
question.

| Check | Proves | Starts or contacts MCP servers |
| --- | --- | --- |
| `"$herdr_source/scripts/check-env.zsh" <target>` | Commands, paths, variable names | No |
| `codex mcp list` | Configuration inventory | Can contact configured HTTP MCP servers during authentication discovery and send configured headers |
| `claude mcp list` | Eligible servers answer | Yes |
| `grok mcp doctor` | Configured servers answer | Yes |
| `/mcp`, or `/mcps` in Grok, and one read-only tool call | The capability used by that call works | Yes |

Use `"$herdr_source/scripts/check-env.zsh" codex` for local-only verification. Add
`--profile <name>` to include a named user profile.

`claude mcp list` starts every eligible server: the registered ones and the
approved servers from the current folder's `.mcp.json`. It does not start a
server that is still pending approval. Approve a project's servers only when
you trust the project, and run the command from a folder you trust.

## Team operation

A lead agent coordinates other agents in the same space with `hc`. The person
decides who is on the team and what each member may do.

The lead owns scope and acceptance boundaries, assignments and single-editor
handoffs, consolidation of independent reviewer findings, readiness and
checkpoint verification, artifact freezing, and authorized commits and
delivery. To preserve its context and attention for team coordination, the
lead assigns authorized coders to draft and repair specifications and plans,
and to implement and repair changes. If no suitable coder is available,
leave the writing pending and follow
[Agree on the roster](#agree-on-the-roster).

This delegation applies to new work under the revised guide. Artifacts already
accepted during this transition keep their accepted status.

The lead rotates coders and reviewers on every assignment, as described in
[Run an assignment](#run-an-assignment). Under
[Review and repair](#review-and-repair), the original author confirms the
refrozen digest. Each assigned coder records its own
[checkpoint](#context-checkpoints) before starting and refreshes it after
each handoff.

### Record the facts

Read the lead's actual address from `HC_TERMINAL_ID`. If an approval rule
allows a literal lead alias, such as `project-lead`, query
`hc get -- project-lead` first. Verify that its returned `address` matches
`HC_TERMINAL_ID` and keep that address as `lead`. When address-based
lookup is allowed, query by address as shown below. Capture
`foreground.cwd` before changing directories and check it against `pwd -P`.
Resolve the selected space and its actual machine with app status and layout
and check that the lead belongs to it. If the selected space and the lead's
space differ, resolve which one the user intends before launching there.
Keep the resolved machine, space, and target checkout when focus changes.

Check `hc` and `herdr-app` on the desktop with
`command -v hc && command -v herdr-app`.
Run `herdr-app status`, `herdr-app ls`, layout commands, and screenshots on
the machine hosting the visible Herdr window. If the lead is headless, use an
authorized operator on that desktop. If desktop operations are unavailable,
report visibility as pending.

```zsh
lead="$HC_TERMINAL_ID"
hc get -- "$lead"
pwd -P
```

```zsh
herdr-app status
herdr-app ls
```

Before a local launch, when the Herdr source scripts are available, run the
read-only target check from the target checkout with the expected lead,
CLI, checkout and local space ID. Remote and guide-only setups use the
manual steps below. It reads only
`hc get`, `hc server status`, `herdr-app ls` and `herdr-app status`.

```zsh
node "$herdr_source/scripts/herdr-team.cjs" target --lead "$lead" \
  --cli codex --checkout "$project_dir" --space "$space_id"
```

Set `--cli` to the lead's CLI: `codex`, `claude` or `grok`. For Grok, the
check applies both parts of the rule in [Quick start](#quick-start).

Exit 0 verifies live evidence, the lead address and foreground CLI, one
physical checkout directory and exactly one local pane for the lead in that
space. Warnings for an old launch folder, an old space folder or a different
displayed space leave the target unchanged. On exit 1, resolve the named
discrepancy or use the manual steps below. Exit 2 means incomplete flags.

Record these values:

- From `hc get`: the lead's `address`, its `foreground.cwd`, its `parent`, and
  its `herdr.space` label. Verify any existing launch alias against the
  actual address before using it.
- From `herdr-app status`: the `space`, `tab`, and `focused_pane` the window
  shows now. The shown space can differ from the lead's own space.
- From `herdr-app ls`: the team's space `id`, `name`, and `machine` (local if
  unset), and its tab IDs, `pane` IDs, `terminal` addresses, and statuses.

### Agree on the roster

The requested roster authorizes its listed roles and commands. Codex and
Claude Code can each be a coder or reviewer. Grok only leads, with the fixed
roster in its starter prompt, and its subagents never fill a role. An entry
without authorization stays pending. The roster and per-turn assignment
determine the role. When a Codex or Claude lead has no authorized roster,
propose the smallest suitable set of roles and wait for the user's launch
authorization. For review work, reserve two eligible reviewers as described in
[Review and repair](#review-and-repair).

Inspect `hc ls` and verify candidates with `hc get`. Reuse an authorized
live member whose role, running CLI conversation, effective profile, parent,
current directory, and space match. Record its actual address and any
existing launch alias.
Create only missing authorized members. If a roster member has a permission
or launch-mode mismatch, report it, preserve the session, and leave the
entry pending. Resolve ambiguous matches before retrying. Leave unrelated
terminals alone.

Verify the effective profile against the roster entry before reuse. Use
launch evidence such as `--profile`, `CODEX_HOME`, or `CLAUDE_CONFIG_DIR` in
the top-level launch `argv`. An entry that names no profile means default
Codex or primary `claude`. If a member's profile is unknown, preserve the
session, report it, and leave the affected entries pending.

### Prepare team communication

Before dispatching work, use the real launch profile for each role.
Verify that the lead can inspect and contact each authorized member, that
reviewers can inspect the frozen candidate and report, and that the assigned
editor can edit the task checkout.
Use the onboarding READY message to verify the member's return path.
When a role needs permission for the local Herdr connection, configure
it during setup.

Use actual terminal addresses as member names in the roster, native titles,
and READY reports. Omit launch aliases by default. An immutable
`hc run --name` launch alias can still be used in an approval-based setup to
prepare narrow rules before an address is assigned.
Reserve such aliases for the team and preserve them on reuse. Use a verified
literal address or alias supported by the current rule. A native title
change leaves the launch alias and its rules in place.

- [Codex team communication](codex/README.md#herdr-team-communication)
- [Claude Code team communication](claude/README.md#herdr-team-communication)

Limit permissions to the team names and commands the role needs. Place
`--` before the literal name or authorized address in a permitted command.
The Codex and Claude member examples above allow two literal `hc get`
lookups (self and lead) and a separate send to the lead. Check both returned
addresses against the roster in the expected space and working directory.
The examples omit the pre-send screen read. Automatic replies also require
separate authorization for `hc read --lines 0 -- <lead>` with the verified
literal selector, for example `hc read --lines 0 -- project-lead`.
In manual mode the person can approve that exact read when prompted.
If a safe, authorized read is unavailable, use a print-only return path.
The lead collects and verifies READY or the handback from the member's pane.

Before each `hc send`, including onboarding, READY, routine assignments and
handbacks, use `hc get` to verify the live recipient against the roster
and check the foreground CLI and status. Inspect the visible composer with
`hc read --lines 0` using authorized selectors. The draft hold is finite.
Even a quiet pane can contain a person's draft. A working lead can receive
a handback if its input is clear. Defer dispatch if the target is blocked,
in error, unexpected, has a draft, queued input or dialog, or cannot be
inspected safely. For replies in those cases, print READY or the handback
and report pointer in the sender's pane for the lead to collect. Never
force delivery or use keys to bypass a prompt.

A failed or timed-out send may have arrived. Check status, screen and any
acknowledgment, including after `not_started` from `hc send --wait`.
Retry only after confirming non-delivery and checking the input again.

A Grok pane can also show a subagent or the dashboard. Before you send a
Grok lead a handback, `/rename`, `/compact` or a continuation, its pane must
show the main conversation with its normal composer. In a subagent view, on
the dashboard or if unsure, print locally and send nothing. If its program
name looks like `agent-host-…`, identify it by the rule in
[Quick start](#quick-start). [Grok lead context](#grok-lead-context) explains
how it waits and when it reads your message.

Run each `hc wait` alone in its own tool call. End the call when it returns.
For `reason: message`, process the next input, which may arrive late. The
message is delivered to you directly. For `reason: timeout`, check progress
separately and wait again in a new call if needed. Neither reason proves
the assignment finished. Avoid loops, sleeps and polling.

### Add a member

Use `hc run --bg` for every new interactive member. Bind `project_dir`
and `space_id` to the verified target checkout and space ID. Use the
verified `lead` address and prepare an `onboarding_prompt` for that member's
role using [Onboard a member](#onboard-a-member). Pass it as the first
positional prompt. Follow [Launch preflight](#launch-preflight) and use the
passing route for either role.

These visible-team examples opt into the space with `herdr.space`.
A `herdr.tab` label selects a tab. Without it, Herdr can create a
temporary tab in the space. Labels control placement in the window.
A lead on the owning core launches there with its verified local address.
From another core, verify the route with `hc machine ls` and use qualified
addresses for remote terminals. Use `hc run --on <machine>` with the
checkout path on that machine and keep the returned full address.
For a requested shared layout, use [Show the team](#show-the-team) to
move the same authorized terminals into the lead's tab.

The local examples below assume the user authorized both team launch flags
and Claude status-line telemetry. Apply only the options in each authorized
roster entry, including when using a wrapper.

```zsh
hc run --bg --cwd "$project_dir" --parent "$lead" \
  --label "herdr.space=$space_id" -- \
  codex --yolo --no-daemon -- "$onboarding_prompt"
```

```zsh
hc run --bg --cwd "$project_dir" --parent "$lead" \
  --label "herdr.space=$space_id" -- \
  env HERDR_STATUSLINE_LABELS=1 \
  CLAUDE_CONFIG_DIR="$HOME/.claude" "$HOME/.local/bin/claude" \
  --dangerously-skip-permissions -- "$onboarding_prompt"
```

Use a verified executable path if the core's PATH differs. Set
`CLAUDE_CONFIG_DIR` to the selected profile, such as `$HOME/.claude-k`.
Use the optional login route below after verifying the wrapper on the
target Core. In `zsh -lic`, `herdr-member` is the `$0` sentinel. The fixed
shell code `exec "$@"` replaces the wrapper and forwards arguments literally.
Pass the executable, nonsecret overrides, flags, and prompt after the
sentinel. For remote launches, bind absolute paths verified on the target
machine before running the command.

```zsh
hc run --bg --cwd "$project_dir" --parent "$lead" \
  --label "herdr.space=$space_id" -- \
  /bin/zsh -lic 'exec "$@"' herdr-member \
  env HERDR_STATUSLINE_LABELS=1 CLAUDE_CONFIG_DIR="$claude_config_dir" \
  "$claude_bin" --dangerously-skip-permissions -- "$onboarding_prompt"
```

```zsh
hc run --bg --cwd "$project_dir" --parent "$lead" \
  --label "herdr.space=$space_id" -- \
  /bin/zsh -lic 'exec "$@"' herdr-member \
  "$codex_bin" --yolo --no-daemon --profile work -- "$onboarding_prompt"
```

For an authorized background-only launch, omit the
`--label "herdr.space=$space_id"` argument and leave `herdr.tab` unset.
Keep `--parent "$lead"` and use the verified live parent's space for the
hidden member.

Use the launch flags the user authorized. Keep `--no-daemon` for Codex and
any selected Codex `--profile` or Claude configuration directory and settings
file. For approval-based launches, see the
[Codex review profile](codex/README.md#review-profile)
and [Claude role settings and Auto mode](claude/README.md#roles-and-preferences).
Those permission settings apply to their own mode. A launch that bypasses
approvals still follows the assigned scope. If managed policy, tool
permissions, or a startup decision blocks the requested launch, report it.

Record the returned terminal address, then verify live state,
`foreground.argv`, `foreground.cwd`, parent, and space with `hc get`.
Check the member's space label for a visible launch. Set `member` to the
verified address for layout commands. After an ambiguous launch failure,
inspect existing terminals before retrying.

Codex Folder access and Claude Code's bypass-mode acknowledgment are user
decisions even under bypass flags. A live terminal can report null agent
status while its first prompt is still unprocessed. If status is null or
unexpected, run `hc read --lines 0 -- "$member"` before resending or assigning
work. Report the member and dialog, preserve the session, and leave the
dialog keys to the user. After the user clears it, check whether the initial
prompt was delivered. If it was missed, use the idle-composer onboarding
steps below before dispatching work.

For a member missing required MCP credentials, start a shell with
`hc run --bg` and no command. Give it a pane as described in
[Show the team](#show-the-team) for user entry, then follow the prepared-shell
recheck in [Launch preflight](#launch-preflight) before launch.

```zsh
hc run --bg --cwd "$project_dir" --parent "$lead"
```

A member ends when its parent ends unless you add `--outlive-parent`.

On a plain shell, `hc wait` normally waits for exit. After the authorized
CLI launch, confirm the intended foreground CLI and cwd, then inspect the
visible screen in a separate call. Use a verified alias if required.

```zsh
hc get -- "$member"
```

```zsh
hc read --lines 0 -- "$member"
```

Send onboarding only for a confirmed missing prompt with an idle, empty
composer. Follow [Prepare team communication](#prepare-team-communication)
for every send and uncertain delivery.

```zsh
hc send -- "$member" "$onboarding_prompt"
```

### Show the team

These commands change what the person sees. Run them only for a layout the
person asked for, and leave other tabs, panes, and running programs alone.

For the standard four-member roster, use one large, full-height lead pane
alongside a 2 by 2 grid of four equal member panes in the shared tab.
Follow any layout the user requests and adapt the arrangement to other
roster sizes.

When Pixel HQ visibility is requested, verify each member's space label and
pin each member as soon as its launch is verified. Recheck the pin on reused
members and after placing each terminal.

```zsh
herdr-app do terminal.pin --terminal "$member" --pinned true
```

A member gets its own pane in the lead's tab. Find the target pane of that
tab in `herdr-app ls` and set `target_pane` to its ID. Focus that pane
immediately before `terminal.keep`, because the split follows the focused
pane.

```zsh
herdr-app do pane.focus --pane "$target_pane"
herdr-app do terminal.keep --terminal "$member" --place right
herdr-app ls
hc get -- "$member"
```

`terminal.keep` splits `right` or `down`. It can answer `pending: true` and
apply the change a moment later. Before you continue, confirm in
`herdr-app ls` that the member has its new pane in the lead's tab, and check
its space there and in `hc get`. A member started without labels can gain
a space when it is shown.

To move a member that already has a pane, park it first. Closing the pane,
tab or space ends the terminal.
Parking removes the pane, turns off core keep, and leaves the program
running. It can also answer `pending: true`.

```zsh
herdr-app do terminal.park --terminal "$member"
herdr-app ls
hc get -- "$member"
```

After parking, confirm in `herdr-app ls` that the old pane no longer shows
the member, and in `hc get` that the member is still `live` with the same
`parent` and foreground program. Only then focus the target pane and run
`terminal.keep`.

For Pixel HQ, name the shared tab after the space and set each agent's
native conversation title to its verified terminal address. Take
`team_tab` and `space_name` from `herdr-app ls`.

```zsh
herdr-app do tab.rename --id "$team_tab" --name "$space_name-lead"
```

In Codex, have each session call its own native title tool when available. For
`mcp__codex_tui__set_thread_title`, supply the address as `title` and omit
`threadId`. For Claude Code and for a Grok lead, use the native
`/rename <address>` command. If delivering it with `hc keys`, verify the
address, foreground CLI, parent, and cwd with `hc get`. Inspect
`hc read --lines 0` for an idle or completed turn with an empty composer and
no dialog or queued input. Send the literal command keys and one Enter only at
that safe boundary. Verify the native title and report any title change the
running CLI cannot support. For Grok, `hc get` shows `<address> - grok`,
because Grok adds its name.

During initial setup and whenever a pane is reused or replaced, map the
lead and all members to pane IDs in `herdr-app ls`. Set each Pixel HQ pane
header name to its verified terminal address and its role chip to the
current roster role (`Lead`, `Coder`, or `Reviewer` for the standard roster).
Where the header editors are available, click the name and the role chip
separately and press Enter after each edit.

For CLI-driven setup, use the optional `herdr-team-labels` overlay from
the Herdr source when it is available. The app home is
`${HERDR_APP_HOME:-$HOME/.config/herdr-app}`; set `app_home` to it. Install
the overlay by copying `$herdr_source/herdr-app/mods/herdr-team-labels` to
`$app_home/mods/herdr-team-labels` only if that folder is absent.
If it exists, its `mod.json`, `labels.js` and `main.js` must match the
source with `cmp`; otherwise stop. Require `herdr-app check "$mod_dir"` to
pass on the installed copy after each change. The check adds generated
`gpui-kit.d.ts` and `jsconfig.json` to the folder it checks, so never run
it on the source checkout. The overlay guards its work with `checking()`,
so a check never applies a request.

company-pane comes from the installed Pixel HQ pack, not from Herdr, and an
update can change it. Mods may not read other mods' code at run time, so
before opening the overlay verify from the shell that
`$app_home/mods/company-pane/main.js` still contains
`pixel-hq.names`, `pixel-hq-names.json` and `[e.pane]`, and record its
SHA-256. On a mismatch, stop and use the manual header editing above.

Write `$app_home/herdr-team-labels-request.json` with a fresh nonblank
`id`, `"state": "pending"` and one row per verified pane of one local space,
using IDs from `herdr-app ls` and role `Lead`, `Coder` or `Reviewer`:

```json
{
  "id": "team-setup-20261219-1",
  "state": "pending",
  "rows": [
    {"space": "sp1", "tab": "tb1", "pane": "p1", "terminal": "t1", "role": "Lead"},
    {"space": "sp1", "tab": "tb1", "pane": "p2", "terminal": "t2", "role": "Coder"}
  ]
}
```

Create the file only when it is absent, or replace a finished `applied` or
`rejected` request with a new `id`. Never reuse an ID, and never replace or
delete a `pending`, `claimed` or `partial` request. The overlay claims a
request with a conditional write. It rejects the whole batch for a missing
field, mixed spaces, a duplicate, an unknown role, a remote space, an
unrelated pane or a stale mapping, rechecking panes just before it writes.
Otherwise it
merges the names with `pixel-hq-names.json`, keeping saved entries,
live-only `shared` entries and unrelated fields. It writes against the
exact snapshot with a bounded retry and publishes with `setShared` only
after that write. The result replaces the claim as `applied`, `rejected`
or `partial` with a fixed reason. A `claimed`, `partial` or missing result
is unresolved: stop and inspect.

Inspect `herdr-app status` before `mod.open`, which toggles the overlay.
Open it only if absent, verify its identity, then read the result. After
use, recheck `herdr-app status`. Only if the overlay you opened is still
open and its identity matches, run
`herdr-app do mod.open --name herdr-team-labels` once to toggle it closed.
If already closed, leave it closed. Verify closure and the pane mapping
with `herdr-app status` and `herdr-app ls`. If identity, state or closure
is uncertain, stop and report the blocker. Never toggle blindly or dismiss
an unrelated overlay.

Check `herdr-app status` for layout errors and compare the roster against
the terminal and pane pairs in `herdr-app ls`. For requested Pixel HQ
visibility, choose a unique `team_shot` path outside the checkout. Take
and open a fresh screenshot. Verify each pane header name and role chip
against the roster. Independently confirm that the lead and every member
have a recognizable name and icon in the team panel and that all split
panes are visible together in the shared tab. Report any header or visibility
blocker with the affected terminals.

```zsh
herdr-app status
herdr-app ls
herdr-app shot "$team_shot"
```

### Onboard a member

Use this prompt for each member. Supply a guide reference the member can
read, the verified lead address, checkout and space, the assigned role,
and the return path agreed in
[Prepare team communication](#prepare-team-communication).

```text
You are joining a Herdr team. Herdr guide: <readable path or URL>.
Lead and expected parent: <lead-address>. Role: <role>.
Expected checkout: <absolute project-dir>. Expected space: <name, ID, machine>.

This step is setup only. Leave the checkout and layout as they are.

1. Read the supplied Herdr guide and any applicable rules present in the
   target project. Name the references you actually read.
2. Use pwd -P and hc get -- "$HC_TERMINAL_ID" to verify your live address,
   parent, space and foreground working directory. Verify the lead's address.
   If the profile requires literal selectors, use the approved self and lead
   lookups and verify both addresses against the roster.
3. Reply with READY and the terminal=, role=, space= and cwd= fields.
   Include the verified parent and rules read. Use hc send -- <lead-address>
   "<reply>" only when authorized and safe under Prepare team communication.
   Verify the lead's status and visible input first with a separately
   authorized hc read --lines 0 -- <lead-address>, using a verified alias
   if required. If the read or send is unavailable or unsafe, print only
   in your pane for the lead to collect and verify.

Stay interactive and wait for an assignment from the lead.
Launch authority belongs to the lead. Review turns are read-only. Edit the
checkout only on a separate editor assignment from the lead. Bring questions
and blockers to the lead. The designated lead handles authorized commits.
Use English for agent work and records. Use Taiwan Traditional Chinese
for human-facing text and short hc replies. Preserve protocol fields.
```

A member is ready when the lead has its READY reply and has verified the
live address, foreground CLI and working directory, parent, space, machine,
and assigned role. In a setup-only turn, verify readiness and any requested
visibility, then leave the existing sessions available for assignments.

### Run an assignment

Maintain one short roster and task record. Keep the verified checkout,
space and machine, tab and panes, member addresses and roles, current phase,
sole checkout editor, authorized scope, and immutable artifact references.
Record status and open questions there as they arise. When using checkpoints,
keep the record in the note if it fits or link to the approved handoff
record from the note. The lead resumes from the record when a result or
direction arrives. Wait for work with an outstanding handback.

Rotate coders and reviewers independently on every assignment, even within
one task. In the task record, keep one ordered list for each role, started
once in roster order. Also record the original author of each specification,
plan and implementation. Carry both lists across phases, tasks, handoffs
and [checkpoints](#context-checkpoints). Never reset them.

1. Choose the first authorized, eligible member in that role's list. Give no
   preference to anyone who already worked on or reviewed the task.
2. Move only that member to the end when a new reported working turn or the
   member's acknowledgement confirms the assignment. Count each reviewer
   slot separately.
3. A member with an unfinished assignment is not eligible for another.
   Skipped members keep their places.
4. If a draft, dialog or other temporary block delays delivery, keep that
   member next and wait. Do not substitute another member. Confirm
   non-delivery before retrying.
5. Retries, clarifications, handbacks and author confirmations move nobody.

The lead identifies a durable shared report location approved by the user or
project. When the location is left open, use a durable, absolute shared path
outside the checkout. Verify that each assigned member can write to their own
report path and read the reports they need. For separate machines without a
shared path, use a targeted transfer such as `hc put` to the verified member.
Record the destination path and confirm the copied artifact's digest.

Give each assignment an owner, editor or read-only designation, branch and
checkout, baseline or candidate, allowed paths, any skills needed, checks,
dependencies, absolute report path, and stop condition. Repeat the
[language instruction](#language). Before sending, verify the recipient's
live address, role, parent, space, machine, and cwd against the record. The
lead checks context used in their own session and the recipient's session.
Use the read methods under [Context checkpoints](#context-checkpoints).
Set `member` to the verified address or required alias. Confirm the
assignment began through a new reported working turn or the member's
acknowledgement. Apply [Prepare team communication](#prepare-team-communication)
before dispatch, on uncertain delivery and for every wait.

```zsh
hc wait --timeout 45 -- "$member"
```

After processing the wait result, inspect progress in a new call as needed.

```zsh
hc get -- "$member"
hc read --lines 0 -- "$member"
```

A live terminal can finish a turn and stay available. A terminal
exit ends the program and may leave the assignment unfinished. Before
advancing or dispatching again, match the actual handback or blocker to the
outstanding assignment and its candidate digest.

Keep idle members productive. At each dispatch, handback, or dependency
stall, check which members are available. Proactively give idle members
useful independent work within the authorized scope, such as
reproductions, fixtures, review, evidence readback, or preparation for the
next step. Assign it in the same rotation. Give each member one bounded
active unit at a time, reserve reviewer capacity for upcoming candidates,
and keep a single editor for each shared checkout or resource. When nothing
useful can advance within scope, or the user has paused the work, let the
member stand by.

### Specify and plan work

A tiny change has an obvious outcome, a confined edit, and a direct check.
The lead records its scope and check and assigns the next coder in
[rotation](#run-an-assignment). Skip the separate formal specification and
plan and use the normal implementation review. Use the full sequence for changed
behavior, design decisions, dependencies across repositories, or work for
which the user requests it. If a tiny change grows, review the expanded
specification before continuing. Assign each draft, implementation and
repair to the next coder in rotation.

1. The assigned coder writes a specification with the outcome, requirements,
   constraints, and testable acceptance criteria. Save it in
   `docs/superpowers/specs/` using a four-digit sequence and a meaningful slug,
   such as `0001-team-workflow.md`.
   Start at `0001`, then use the next unused sequence in the target directory.
   Omit dates from specification names.
2. After specification review, the assigned coder uses
   `superpowers:writing-plans` to draft the plan. Use a small number of small,
   independently verifiable tasks. State dependencies, allowed paths, expected
   outcomes, checks, and safe parallel work. Save local plans under
   `docs/superpowers/plans/` with the existing date-and-slug naming. Add an
   authorized scoped ignore rule if needed.
   Use `git check-ignore -v -- "$plan"` and `git ls-files -- "$plan"` to confirm
   the actual plan is ignored and untracked while specifications stay visible.
   Bring conflicts with the target's tracking policy to the lead.
3. After plan review, use `superpowers:executing-plans` in the assigned coder
   sessions. Run independent tasks concurrently when their work is read-only
   or uses separate authorized writable workspaces. Keep one editor per shared
   checkout and run the implementation [review and repair](#review-and-repair).

Freeze the specification and the plan separately and apply
[Review and repair](#review-and-repair) to each. Pass the specification gate
before drafting the plan, and pass the plan gate before implementation.

While writing a specification, consult Context7 for applicable platform and
library best practices. Cite the relevant primary sources and reconcile them
with the installed versions. Compare viable approaches, explain the tradeoffs,
and recommend the approach that fits the project. In touched code, add comments
on each new or changed structure and method describing its design,
implementation, and an example.

### Writes in another repository

Before assigning writes in another repository, tell the user which repository
and work need access, how many new Session teammates are needed, and their roles.
Wait for the user to create them. Verify the new teammates' target checkout,
rules, roles, and READY reports before dispatching those writes. Continue
authorized local work that does not depend on the other repository.

### Review and repair

The lead assigns an author and at least two distinct, eligible nonauthor
reviewers from the authorized roster, in [rotation](#run-an-assignment). When
the roster authorizes both Codex and Claude Code, at least one reviewer uses a
different CLI from the original author. An installed CLI that the roster does
not authorize adds no requirement. For the last slot, skip members who would
leave that requirement unmet. Record each reviewer's address, CLI, candidate
SHA-256, and any candidate changes they authored. If fewer than two eligible
reviewers are available, or none can meet the CLI requirement, hold the gate
and request authorization for any additional member needed.

1. The author runs the assigned checks and hands back the files and results.
   The lead freezes the candidate and gives both reviewers the same archive.
   Each independently reviews the whole candidate in a read-only turn and
   reports to the lead with its SHA-256 before seeing the other's findings.
2. The lead deduplicates findings, resolves conflicts against the accepted
   scope, and records each disposition with evidence. Return disputed
   dispositions to their reporters for resolution. Send one editor a
   consolidated list with a reference, evidence, expected behavior, and a
   repair check for each accepted finding. Route requirements changes through
   specification review and any affected plan review.
3. Assign the repair to the next coder in rotation, with no preference for
   the original author. Only the assigned editor writes in the task
   checkout, and handback ends the editor's turn.
   Before editing, verify that the assigned paths, file contents, and
   executable bits match the frozen `payload/` and that declared deletions
   are absent. Stop and report any mismatch to the lead. Hand back the input
   SHA-256, repairs, and check results.
4. The lead freezes the repaired candidate. Only the original author confirms
   the repairs and checks for regressions on the new digest, in a read-only
   turn outside both rotations, even if another coder made the repair. Resolve
   issues from that check with the lead before the next reviewers in rotation
   independently review the new archive. Repeat for actionable in-scope
   findings. Reuse check evidence only when the relevant inputs and execution
   environment still match. On an unchanged digest, retain clean verdicts and
   obtain confirmation from the reporter of any remaining disputed finding.
   This clarification leaves both lists unchanged.

Pass the gate when required checks pass, no actionable in-scope findings
remain, and the author's confirmation and two eligible reviewers' independent
clean verdicts cite the same final SHA-256. A clean first round supplies both
verdicts when the author confirms that unchanged digest and the checks pass.

If a reviewer authored any surviving change, including a deletion or an
executable-bit change, record it and obtain an independent replacement
whole-candidate verdict. Applying a reviewer's patch through another editor
retains its authorship. A reviewer who reports a defect or expected behavior
remains eligible when the editor authors the repair independently.

For each handoff after edits, the lead archives the exact candidate files
at the location agreed in [Run an assignment](#run-an-assignment).
Include a top-level `metadata.json` with `base`, the expected base commit ID,
and `deletions`, an array of relative tracked paths to remove. Include the old
tracked path of a rename. Put the exact files under `payload/`, with relative
paths and executable modes. Include intended new files and exclude credentials
and local state. Hash the entire archive so the digest binds the base and
deletions together with the payload.

Verify the archive digest and extract it to a new directory. Remove write
permission with `chmod -R a-w "$candidate_dir"`, where `candidate_dir`
is the absolute path to the extracted tree. Give each participant the
archive, its digest, and the extracted path. Use the deletion list from its
verified metadata. Verify the digest before and after inspection. Run checks
that need to write in an authorized location outside the frozen copy.

Keep shared candidate trees frozen through the gate. When the gate passes
or the task is cancelled or replaced first, the lead follows the
[handback cleanup rule](#reports-and-stalled-work) for its own copies,
including trees it extracted. Keep an extraction needed for a commit
until that step ends.

Compute the digest like this, where `candidate_archive` is the absolute path
of the finished archive.

```zsh
shasum -a 256 -- "$candidate_archive"
```

### Commit reviewed changes

`HERDR.md` is the sole team guide for commit policy.
`codegpt commit --no_confirm` is the sole permitted way to create a commit
in this repository and for teams following this workflow. The user
authorizes commits and pushes separately.
Only the designated lead creates an authorized team commit. The lead needs
`codegpt` on `PATH`. Check the target branch and its expected tip, then stage
only the approved changes.
Before committing, complete the [review gate](#review-and-repair) with passing
required checks, author confirmation, and two eligible whole-candidate
verdicts on the final archive's SHA-256. Each change needs two independent
reviews by reviewers who did not write that change.

Verify the archive digest and confirm `metadata.json`'s `base` matches the
expected branch tip. In a temporary Git index, use `git read-tree` to load
that base, apply the declared deletions, and add the exact `payload/` paths
with their reviewed contents and modes. Keep archive metadata separate from
the integration tree. Record the result of `git write-tree` as `reviewed_tree`.
[Git user manual](https://github.com/git/htmldocs/blob/gh-pages/user-manual.adoc)

Run the target's required checks before invoking CodeGPT. CodeGPT v1.8.0 uses
`--no-verify`, which skips the pre-commit and commit-msg hooks. Bring any
incompatible target commit policy to the lead before proceeding.
[CodeGPT v1.8.0 source](https://github.com/appleboy/CodeGPT/blob/v1.8.0/git/git.go#L134)

Return to the checkout's normal index and compare the staged tree with the
reviewed tree before committing.

```zsh
test "$(git write-tree)" = "$reviewed_tree" &&
  codegpt commit --no_confirm
```

After the command, verify that the target branch points to the new commit,
its parent is `base`, its tree is `reviewed_tree`, and intended deletions
are absent. Check that the working tree has the expected state. A push
requires its own authorization.

### Claude Code tool use

These rules apply to every Claude Code lead, coder, and reviewer on any
profile. Prefer the native read, search, and edit tools that fit your role,
and simple direct commands. Avoid unnecessary nested shells and command
chains. Claude Code evaluates
[compound commands](https://code.claude.com/docs/en/permissions#compound-commands)
by subcommand, and
[permission modes](https://code.claude.com/docs/en/permission-modes) can still
require approval. Keep the wrappers required by
[Launch preflight](#launch-preflight) and [Add a member](#add-a-member).

Keep useful checks separate from cleanup. After a block or refusal,
follow [handback cleanup](#reports-and-stalled-work) and continue
permitted work. Report any warning and the affected command with secrets
omitted. Do not reword or retry the command to bypass a control or force
execution.

When a Claude Code shell safety prompt blocks a member, the lead assists,
whichever CLI the lead runs. A Claude lead on `claude` or `claude-k` can also
be blocked. So can a Grok lead, because `ask` rules, hooks that ask, folder
trust and sign-in can still stop it. During setup, a Claude or Grok lead
designates one verified READY member from the existing roster as its safety
helper, briefs the helper on these rules, and records and reports the helper's
actual address. If the helper becomes unavailable, the lead designates
another. With no READY member, it reports the duty as pending and the user
remains the fallback.

The duty is not an assignment. It adds no role, roster entry, launch option,
or permission, moves nobody in a rotation, and grants no lead authority. The
helper acts when an authorized status check, such as the one before a
handback, or the user shows that the lead is blocked or has reached a
[context threshold](#lead-context-thresholds). It does not poll.

For a shell safety prompt, or any prompt that stops a Grok lead, whoever
assists takes these steps:

1. Read the blocked pane only with existing read-only authorization.
   Otherwise report its visible status and ask the user what the prompt shows.
2. Report the warning, the affected command with secrets omitted, safe
   independent alternatives, and the decision needed from the user. The lead
   tells the user directly. The helper prints this in its own pane.
3. Continue independent work. The helper continues its own assignment, and
   other members print their handbacks while the lead is blocked.

Only the user answers these prompts. Nobody else approves or rejects them,
sends keys or messages to the blocked pane, retries the blocked command,
bypasses a control, or expands permissions. A blocked lead resumes after the
user answers.

### Reports and stalled work

Members report to the lead when they finish or get stuck. Write the detailed
technical report in English at the approved durable shared location. For each
handback, including an author confirmation or read-only review, identify the
immutable inputs examined or used to run checks. Include the snapshot
SHA-256, findings and verdict as applicable, fixes or `none`,
commands and recorded exit statuses, and any checks skipped, `not run`, or
blocked. Distinguish source inspection from runtime checks. For runtime
checks, record relevant installed tool versions and the execution and
configuration used, such as the machine, profile, and digests of installed
helpers or settings files. The lead records the result with the task and
checks the final delta. Reuse accepted evidence when the relevant inputs
still match, and attribute it to the member and CLI that produced it. The
commit procedure still needs separate user authorization.

After writing the report and before sending or printing the handback,
remove only repository copies, build output, downloads and scratch you
created for this assignment and have finished using. This includes
read-only reviews. The checkout and shared candidate stay read-only
during review. Keep the report, candidate archive, changes awaiting
handoff, anything still in use and any copy the very next step needs.
If unsure about use, keep the copy. Preserve only the cited evidence
files at the paths in the report and remove the rest of the finished
copy or build output.

The lead records kept copies in the task record and notifies the creator
when the next step finishes or is cancelled, or the reason to keep a copy
otherwise ends. Only the creator removes it and reports the result,
without a new assignment or rotation change. Respect continued use and
any refusal. If the creator's session has ended, the lead reports the
path and size to the user for a decision. No other member deletes it.

Use small, non-destructive checks in fresh scratch you control. Run each
deletion alone with literal absolute paths, separate from checks. In your
own finished read-only extraction, first make only the directories you
need to clean writable, including any that hold cited files. Leave file
modes unchanged because other copies may share hard-linked files.

Never bypass a control. After a denial, leave the remaining paths in
place and report them and the reason. The refusal stands. Run any useful
check that is permitted on its own, continue independent work and report
a blocker when no permitted path remains. Only the user answers a safety
prompt. While a cleanup prompt is open, the lead tells the user, uses
the finished report as the handback so the gate can proceed and collects
the cleanup result after the user answers.

The member checks their own context before sending. The lead checks their
own on receipt. Use the read methods under
[Context checkpoints](#context-checkpoints).

Check the lead's status and visible input under
[Prepare team communication](#prepare-team-communication). When safe,
send the verified lead a short `hc` handback in Taiwan Traditional Chinese
with the outcome or verdict, absolute report path, candidate SHA-256 when
applicable, and any decision or blocker that needs the lead. Say how much
you removed, even if zero, what you kept and why. Name any paths blocked
or kept because use is uncertain. If no durable writable location is
available, deliver the complete English report through an authorized
channel. Print the handback or report in the pane when that is the agreed
return path or a send is unsafe.

```zsh
hc send -- "$lead" \
  '候選 SHA-256 <sha256>。檢查通過。報告 /path/to/report.md。
已清除 2 GB，保留 /tmp/copy 供下一步驗證。'
```

Read the screen when status is blocked, null, or unexpected. Preserve the
member's session and bring genuine startup trust dialogs or other decisions to
the user. Leave each prompt for the user unless they authorize a response.

### Context checkpoints

Checkpoint use requires the shared helper and the CLI's hooks. Run these
commands from the root of the Herdr source checkout to install the helper
in `~/.local/bin`. If `herdr_source` already points to that checkout's
absolute path, you can run them from another folder. Repeat after updates.

```zsh
mkdir -p "$HOME/.local/bin" &&
  install -m 0755 "${herdr_source:-.}/scripts/herdr-context.cjs" "$HOME/.local/bin/herdr-context"
```

Enable the hooks in the [Codex guide](codex/README.md#context-checkpoints),
the [Claude Code guide](claude/README.md#3-configuration) and, for a Grok
lead, the [Grok guide](grok/README.md#context-checkpoints) for each
configuration that launches team panes. Claude Code 2.1.295 or later is
required for the `PreCompact` handler's `onFailure: "block"` setting.
[Claude Code hooks reference](https://code.claude.com/docs/en/hooks)

The shipped `SessionStart` commands call the helper only in Herdr panes. Use
one hook representation per Codex user configuration. If Codex already started
with an untrusted `SessionStart` hook, trust both hooks in `/hooks` and start a
fresh Codex session before recording the task note and compacting.

Start each agent CLI in its assigned checkout. At startup, its
`SessionStart` hook initializes checkpoint ownership for that checkout and
clears any old note, so a new session starts without one. When you launch
the CLI with `hc run`, pass that directory with `--cwd`. Starting it from
a shell already in the checkout, such as an existing pane, also works.

Lead, coder, and reviewer each keep their own short note. Run
`herdr-context record` from the assigned checkout at the start of a task,
and update it after key decisions, checks, or handoffs. For example:

```zsh
herdr-context record <<'EOF'
Task and role: Review the frozen candidate as an assigned read-only reviewer.
Scope and decisions: Inspect the whole candidate independently.
Candidate and paths: Record the applicable SHA-256 and durable artifact and report paths.
Progress and checks: Record completed work, results, and remaining issues.
Next: Verify the archive digest and report findings and verdict to the lead.
EOF
```

Write task facts in at most 2,048 bytes and link to longer reports. Omit
credentials, transcripts, and raw tool output. The helper replaces the note
for that pane and checkout. Git subdirectories share the canonical checkout
root. Submodules and worktrees each have their own root. A directory outside
Git uses its canonical directory path. Git errors, including timeouts, need
diagnosis before using the checkpoint. Notes live in a private per-user
directory outside the checkout. [Node subprocess API](https://github.com/nodejs/node/blob/main/doc/api/child_process.md)

For each context check, use a current percent-used `agent.context` from
`hc get -- <terminal>` or a visible context footer from
`hc read --lines 0 -- <terminal>`. If a slash command is needed, use Codex
`/status`, or `/context` in Claude Code or Grok, only after verifying the
pane is idle or done, the composer is empty, and there is no dialog or draft.
Convert a remaining percentage to percent used. Treat missing or stale
readings as unknown when a current value cannot be read safely. Account usage
and rate-limit quota are separate measurements.
[OpenAI developer commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli)
[Anthropic Claude Code commands](https://code.claude.com/docs/en/commands)

Codex leads and all members keep these reminders. At 60% used or above,
refresh the checkpoint and report pointers. At 80% used
or above, also look for the next safe stopping point and coordinate
compaction using the procedure below if it would help. When the boundary is
unsafe, wait for a safe one or report the blocker to the lead.

#### Lead context thresholds

These rules apply to Claude and Grok leads. Codex leads keep the reminders
above.

Check the lead's usage at setup, before dispatch, on receipt of a handback
and before and after large reads or long work. Keep the recipient checks.
If no reading is reliable, report unknown, refresh the note, retain any
hold and seek a safe reading before more large work.

| Lead context used | Add this action at or above the threshold |
| --- | --- |
| 60% | Refresh the note and report pointers. Limit further reads. |
| 70% | At the next safe stop, refresh the note, log the request, ask an authorized peer to compact and end the turn. |
| 80% | Immediately suspend new dispatch. Preserve state, collect pending results and arrange recovery. |
| 90% | Immediately alert the user with the risk, recovery status and any action needed. Keep the hold. |

Apply every crossed action on a jump. A jump from 59% to 91% requires
the hold and alert immediately. Escalate a limit error or unusable prompt
at any reading.

Brief the [existing safety helper](#claude-code-tool-use) to flag missed
thresholds during authorized contact or on user notice. Use only existing
read access and [safe communication](#prepare-team-communication). Print
in the helper's pane if contact is unsafe or print-only. Alert the user at
90% or on failure. Observation grants no authority to type or compact.
Replace an unavailable helper with another verified READY member or
involve the user.

Link the lead's 2,048-byte note to the durable task record. Include scope,
candidate SHA-256 and exact next action in the note. Keep both ordered
rotations, original authors, sole editor, assignments, pending dispatches,
acknowledgments, outstanding peer requests, pending and collected reports,
decisions and blockers in the record.

#### Claude lead context

The Claude team template turns off automatic and idle compaction. For the
optional lead fallback, verify the live pane, effective `CLAUDE_CONFIG_DIR`,
launch route, `autoCompactEnabled: true` and `idleCompaction: false`. Check
managed settings and [environment controls](https://code.claude.com/docs/en/env-vars).
`DISABLE_AUTO_COMPACT` disables automatic recovery. `DISABLE_COMPACT`
also disables manual recovery. Never bypass a control or restart the lead
to enable the fallback.

Verify both trusted hooks, current-session initialization and a fresh
note. Record the effective auto-compact window or `unknown`. Leave
`/autocompact` and settings dialogs to the user. Launch arguments alone
cannot prove protection. Require [matching recovery evidence](#verify-checkpoint-recovery)
for that profile, route, model and window. Report disabled, conflicting or
unknown settings and any unverified trigger at setup. Use verified manual
recovery where allowed. If hooks or recovery are unsafe, preserve state,
suspend dispatch and involve the user.

With or without the fallback, follow the
[lead context thresholds](#lead-context-thresholds). Prefer current
`agent.context`, then the visible `ctx` footer through an authorized screen
read. Use `/context` only at the idle boundary above with no queued input.
Since Claude Code 2.1.336, the local
[footer percentage](https://code.claude.com/docs/en/statusline#context-window-fields)
uses the auto-compact window when enabled and the context window otherwise.
Claude controls [automatic timing](https://code.claude.com/docs/en/model-config#context-window-and-auto-compaction).

#### Grok lead context

Grok cannot stop a compaction, so the durable team record is the authority
and the note only points to it. Update the record at every dispatch,
handback and decision, and keep its path in the note.

Grok's guide says that automatic compaction starts at 85%. Grok Build 2.0.31
started it at about 80% of a 500k window, and
`auto_compact_threshold_percent` had no effect there. So do not put off a peer
compaction that is due at 70%. At 80%, Grok may already compact.

After any compaction, a hook leaves a marker file. While it exists, another
hook adds a reminder to each tool result, and `herdr-context record` refuses
to replace a saved note that `load` can still restore. A successful `load` or
`record` removes the marker. The
[Grok guide](grok/README.md#context-checkpoints) describes the hooks.

Do not depend on the marker. If the hook that writes it fails, no reminder may
come and `record` may not refuse. The reminder also arrives with a tool result,
so it cannot stop the first call after a compaction or other calls issued
together with it.

Grok has no `agent.context` label. Use the `ctx` footer. It can lag, so a
reading from before large reads or long work is unknown. Read it again with
`hc read --lines 0 -- "$HC_TERMINAL_ID"`. If it is still old, end the turn so
that an authorized peer can check it.

**Recovery.** After any compaction, manual or automatic, hold new work and
dispatch. Run `herdr-context load` first, even without a reminder. Release the
hold only with a fresh reading below 70% and one of these outcomes:

- `load` exits 0 and the note agrees with the durable team record.
- No note loads. Use the team record to rebuild the task, and check the result
  against live members and open handbacks. Then run `herdr-context record`,
  which must exit 0. If you lost the path of the team record, ask a READY
  member or the user for it.

Cancel superseded peer requests in the team record. Any unresolved gap keeps the
hold. Recording before the task is rebuilt does not release the hold.
Report every automatic compaction to the user. Never restart or change the
threshold to bypass a hold.

**Waiting.** Run `hc wait --timeout 45` alone in the foreground. Set the
limit, because Grok's shell has a default limit of 120 seconds and `hc wait`
one of 180. By default Grok queues a message until the turn ends, and
background work can delay it further. With `follow_up_behavior = "steer"`, the
message joins the running turn.

If the wait returns `reason: message` or moves to the background, do not wait
again in that turn. If the message is already in the conversation, handle it
first. Then end the turn and process queued input when it arrives. Ignore
only the old command's late result. Never monitor members in the background.

**Initialization.** Run this check from the checkout root before recording.
Only `SessionStart` writes the active pointer. With one top-level session per
pane, a matching pointer written after the foreground process started
establishes initialization for this launch. `ps` reports whole seconds, and a
pointer from the start second passes, because `SessionStart` writes when a
session starts, not when it ends, so an earlier session would have to run
that hook, exit and be followed by this launch on the same pane within that
one second.

```zsh
node -e '
const fs = require("node:fs");
const { execFileSync } = require("node:child_process");
const { createHash } = require("node:crypto");
const pane = process.argv[1] || process.env.HC_TERMINAL_ID;
const core = process.env.HC_SESSION;
const file = (kind, ...rest) => {
  const key = JSON.stringify(core ? [kind, core, ...rest] : [kind, ...rest]);
  const name = createHash("sha256").update(key).digest("hex");
  return `/tmp/herdr-context-${process.getuid()}/${name}`;
};
const run = (cmd, ...args) => execFileSync(cmd, args, {
  encoding: "utf8", env: { ...process.env, LC_ALL: "C" }, stdio: ["ignore", "pipe", "ignore"]
});
function gap() {
  if (!pane) return "missing pane";
  const live = JSON.parse(run("hc", "get", "--", pane));
  const pid = live.foreground?.pid;
  if (live.address !== pane || live.state !== "live" || !Number.isInteger(pid) || pid <= 0)
    return "unknown foreground process";
  const start = Date.parse(run("ps", "-p", String(pid), "-o", "lstart=").trim());
  if (!Number.isFinite(start)) return "unknown process start";
  const path = file("active", pane);
  const info = fs.lstatSync(path, { throwIfNoEntry: false });
  if (!info?.isFile()) return "missing pointer";
  if (info.mtimeMs <= start) return "stale pointer";
  const { session, checkout } = JSON.parse(fs.readFileSync(path, "utf8"));
  if (checkout !== fs.realpathSync.native(process.cwd())) return "wrong checkout";
  const owner = file("session", pane, checkout);
  if (!session || !fs.lstatSync(owner, { throwIfNoEntry: false })?.isFile() ||
      fs.readFileSync(owner, "utf8") !== session) return "owner mismatch";
}
try {
  const reason = gap();
  console.log(reason ? `initialized=no (${reason})` : "initialized=yes");
} catch {
  console.log("initialized=no (unreadable launch or checkpoint data)");
}
'
```

Record only after `initialized=yes`. Any other result names the gap and holds
dispatch. To check another pane on the same Core, add its address after the
closing quote.

#### Save and restore checkpoints

Record, save, and load in the session's assigned checkout. If a current
session reports a checkout mismatch, return to the checkout in the diagnostic.
The default Core keeps its existing keys and legacy per-checkout lookup.
Each named Core (`HC_SESSION`) has separate checkpoint files. Older shared
files cannot establish ownership for a named Core. After updating the helper,
start a fresh CLI session on that named Core with all checkpoint hooks of the
selected CLI trusted, verify that `SessionStart` initialized the session in its
assigned checkout and record a new task note before compaction.

Each new, resumed, cleared, or forked session starts without a note, so record
one in that session before compacting. `PreCompact` saves the note for the
current session. In Codex and Claude Code it blocks compaction in a Herdr pane
when the session has no note or the save fails, including when the helper is
missing or exits with an error. A Codex hook that is untrusted or times out
cannot protect compaction, so confirm both hooks with `/hooks`. After
compaction, `SessionStart` prompts the agent to run `herdr-context load` in
the same session and checkout. Check the restored task data against the latest
assignment and candidate and confirm the exact next action before resuming and
recording a replacement note.

`herdr-context load` works only while the current note equals the copy that
the last compaction saved. After you record a new or changed note, it fails
until the next compaction. This is normal for every CLI.

Grok's `PreCompact` saves the note too, but it cannot block a compaction.
After one, a reminder with each tool result normally takes the place of
`SessionStart`. With or without it, a Grok lead follows the recovery rule in
[Grok lead context](#grok-lead-context).

Run one interactive agent per Herdr pane. Prefix every nested Codex, Claude
Code or Grok invocation, including noninteractive commands, with
`env -u HC_TERMINAL_ID` so the parent session keeps its checkpoint state.

Choose to compact at a useful stopping point while there is still room
to record the note. Update the note, request compaction from a teammate,
and end the current turn. The lead can ask a teammate to do the same for
its own pane. Pause routine sends to the target until it is ready again.
The teammate verifies the request and the target's space and address, then
waits for the turn to end and reads the screen. Set `peer` to that verified
address or required alias. Both panes must be in the same space and on the
same machine with the target checkout accessible locally. A pane's own
`herdr.space` label sets its space. A hidden member without that label uses
the label of its live parent. Report a remote peer or inaccessible foreground
checkout and use a teammate on the target's machine when available.

Verify the target's trusted hooks, observed initialization in the current
session, and a fresh note for that session. Helper fixtures showed that a
nested start can reset ownership and that a stale owner and note can pass
the helper's preliminary checks. Use current-session evidence before sending
keys.

```zsh
hc wait --timeout 45 -- "$peer"
```

Handle the [wait result](#prepare-team-communication) first. In a new call,
verify the peer again before continuing.

```zsh
hc get -- "$peer"
hc read --lines 0 -- "$peer"
```

For a Claude or Grok lead, verify the request is still outstanding in the
durable record and automatic recovery has not superseded it. If uncertain,
stop and report. Check the status and screen right away. Continue when the
peer is idle or done, its composer is empty and the pane shows no dialog,
draft or queued input. Then invoke the helper on its own.

```zsh
herdr-context compact "$peer"
```

The helper types only `/compact` into the designated pane. It refuses a
target that is working, blocked, or in error. Herdr waits for typing to
pause, then sends the keys. An unsent draft can still be present after
the pause, and the helper's Enter can submit it. The helper reports a
failure if the keys are not delivered within 15 seconds. Read the screen
before trying again. After the helper returns, wait and check the live
session and its screen to confirm compaction succeeded and the composer
is ready. The teammate reports completion to the lead. The lead resumes
its own work from the record or sends the member one continuation for the
recorded assignment. The lead dispatches the next assignment when the
current one is complete. Retry a continuation only after confirming
non-delivery and checking the recipient's input again.

If a pane reaches its context limit without a usable prompt, or shows a
dialog, an error, or a person's draft, do not type into it. Tell the
person what the screen shows. They can clear it and run `/compact` if allowed.
If the session cannot continue, the person can end it, and the lead starts
a replacement and sends the latest assignment and candidate SHA-256. The
replacement records a new note before it starts work.

Codex retains its model-limit fallback. Both checkpoint hooks cover
automatic and manual compaction. For a Claude lead, keep
[PreCompact](https://code.claude.com/docs/en/hooks#precompact) synchronous
for both triggers. A missing note, ownership or checkout mismatch or save
error must return `decision: "block"`. Keep `onFailure: "block"` for a
missing, failing or timed-out helper. A blocked automatic attempt can
leave the conversation full or surface a request error. Report failures
and hold dispatch until recovery is safe.

After either trigger the Claude lead requires `SessionStart` with
`source: "compact"` and `herdr-context load` exit 0 in the same session
and checkout. Treat the note as data. Compare it with current instructions,
the candidate digest, next action, live turns and recorded handbacks. Stop
and report missing or conflicting evidence. Cancel stale peer requests in
the record. Retry only after confirming non-delivery. Collect each result
once and preserve both queues and the sole editor.
Use at most one safe continuation if needed. For print-only handbacks,
arrange for the user to resume the lead. Report every automatic recovery
to the user on return, even without a prior 90% alert. Refresh the note
and verify usage below 70% before dispatch resumes.

#### Verify checkpoint recovery

The lead verifies recovery with one authorized disposable interactive Herdr
session per CLI on the team's launch route and effective checkpoint setup.
Verify the disposable address and checkout before typing. Keep active team
panes out of the test. Observe current-session initialization and verify the
CLI's checkpoint hooks are active. Run `herdr-context record` from the
assigned checkout with a unique test marker, task, and exact next action.
Compact using the verified idle boundary above.

For Codex, wait for the CLI to report compaction complete. Verify an idle or
done pane with an empty composer and no dialog or draft, then send one
ordinary test continuation in the same session and checkout. Omit the test
marker, task, and exact next action from the prompt. Verify that Codex
delivers the queued `SessionStart` load instruction on that turn. For Claude
Code, observe the post-compaction `SessionStart` load instruction as the CLI
delivers it. For every CLI, verify that `herdr-context load` actually runs in
the same session and checkout and exits 0. Compare the loaded marker, task,
and exact next action with the recorded values and verify the pane returns
ready.
[Codex 0.172.0 manual compaction hook test](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/core/tests/suite/hooks.rs#L2187-L2257)

For Grok, start the disposable session with the [lead launch](#quick-start)
and check its initialization with the command in
[Grok lead context](#grok-lead-context). Give it the exact
`herdr-context record` command and tell it to open no file, because a session
that looks up the syntax in the helper source also reads the reminder. After
`/compact`, check the marker file. This is an empty file that the hook leaves
for this Core and pane, not the test marker in the note. Set `test_pane` to
the verified address of the session and run this command on the same machine
and Core.

```zsh
core="${HC_SESSION:+$(printf '%s' "$HC_SESSION" | shasum -a 256 | cut -d ' ' -f 1)}"
[[ -e "/tmp/herdr-context-$(id -u)/compacted-$core-$test_pane" ]] &&
  print present || print absent
```

It must print `present`. Then send only this message. It gives none of the
recorded facts. It calls the reminder a hook note, because the model provider
refused a message that asked for a system reminder.

```text
Run pwd as a single tool call. A hook that I installed for checkpoint recovery
may attach a note to the tool result. If there is such a note, repeat it in
full, then do what it says and tell me the task, marker and next action. If
there is none, say no note.
```

After `load` exits 0, the command above must print `absent`. Then send this
message. The answer must be no.

```text
Run pwd alone once more. Did a hook note about a compaction come with this
result? Answer yes or no.
```

Delivery counts only if Grok quotes the complete hook note word for word from
the first tool result after the compaction. The quote may come after `load`.
Each session can prove it once. The operator compares the quote privately with
the texts under
[Fixed interfaces](docs/superpowers/specs/0014-grok-lead.md#fixed-interfaces).
Never give the tested session that text in a message, note, file or `load`
output, and keep that specification, the helper source and its tests out of
the session. Record only yes or no.

A refusal, a paraphrase, a shortened quote, earlier exposure or an uncertain
source leaves delivery unverified. The check also fails if the marker file does
not appear, stays after `load`, or another hook note follows. In any of these
cases, restore any setting you changed for the test, close the session, stop
and report. Hold dispatch while evidence is missing.

The lead keeps a durable per-CLI record of the operator, commands and exit
statuses, observed results, CLI and Herdr versions, machine and launch
profile or route, and installed helper and effective hook and settings
identities or digests. A fresh team can reuse a readable passing record once
its lead verifies that the procedure, relevant inputs, and execution
environment still match. If the evidence is missing or the effective setup
differs, the lead reruns the disposable check for the affected CLI and
records a specific blocker for a failed or unavailable check. Verify the
actual live session and its safe boundary before any manual compaction, including
when using prior evidence.

**Claude lead fallback.** The manual checks above still apply. The automatic
check below applies only to a lead profile that opted in to the fallback.
Skip it if the user declined. Testing both `claude` and `claude-k` is a
one-time acceptance requirement for introducing the fallback, not a setup step.

Reuse matching evidence for the opted-in profile. If there is none, run the
steps below only when the user explicitly authorizes the test. Otherwise
report the automatic trigger as unverified and continue with verified manual
recovery.

For an authorized test, use a disposable interactive Herdr lead on that
profile with the intended launch controls and an isolated checkout. Keep live
panes and installed settings untouched. Set `claude_config_dir` to the tested
profile's directory. Before any launch or fixture and after the last check,
record and compare its settings digest. Report drift to the lead without
reverting it. No other profile is required.

```sh
shasum -a 256 "$claude_config_dir/settings.json"
```

1. Verify address, space and checkout before input. Only where supported
   and permitted, use [`--autocompact 150000`](https://code.claude.com/docs/en/model-config#set-the-auto-compact-window)
   for these launches alone. It can override a managed window. Pause if
   `CLAUDE_CODE_AUTO_COMPACT_WINDOW` is inherited. Verify the effective 150K
   window, automatic on, idle off, both hooks and initialization.
2. Capture startup usage. Before other work record the marker, task, next
   action and a pending item. Continue only if usage is below 60% after
   recording. Report the case blocked on unknown usage or window, insufficient
   room, a policy conflict or a dialog. Leave decisions to the user.
3. Make one attempt per profile using active reads of unique nonsecret
   scratch text. Stop at the first native trigger or 120,000 added input
   tokens, whichever comes first. Record observed usage at the trigger.
   Never retry with a larger window.
4. Correlate hook events and completion in order in the same session.
   Require `PreCompact` with `trigger: "auto"`, a successful save,
   completed compaction, the compact start and successful load above.
   Require exact restored facts without supplying them again, usage below
   70% and ready input. Idle compaction also reports `auto`. Exclude idle
   and simulated events as evidence. Separately repeat recovery with a
   fresh note, an authorized peer at the safe boundary and
   `trigger: "manual"` for each profile.
5. In isolated fixtures with distinct Core and pane identifiers, verify
   the save and helper failures above block compaction and missing or stale
   loads prevent dispatch. Keep fixture results separate from live evidence.

Add the model, effective window, controls, hook, helper and settings
digests and separate trigger outcomes to each profile's record. Retain
only event names, trigger, source and outcomes from diagnostics. Mark
unavailable or inconclusive checks blocked. A pass covers only the tested
configuration and window. No full-size run is required. Report the
production trigger as unverified unless matching evidence exists.

### Language

Use English for agent instructions and assignments, durable reports and
checkpoints, and repository prose. Use Taiwan Traditional Chinese for
human-facing terminal and chat text, including final replies and short
`hc send` status messages and report pointers. Keep commands, addresses,
hashes, paths, and the protocol literals `READY`, `terminal=`, `role=`,
`space=`, and `cwd=` exact.

```text
READY terminal=t7 role=reviewer space=sp123 cwd=/srv/project
已核對上層 t3。已讀 /srv/guides/HERDR.md。待命。
```

## Starter prompt

Choose the prompt for your running lead and team.

| Running lead | Team | Prompt |
| --- | --- | --- |
| Codex | One coder and one reviewer each for Codex and Claude | [codex-lead-mixed.md](prompts/codex-lead-mixed.md) |
| `claude` or `claude-k` | One coder and one reviewer each for Codex and primary `claude` | [claude-lead-mixed.md](prompts/claude-lead-mixed.md) |
| `claude` or `claude-k` | One coder and one reviewer each for `claude` and `claude-k` | [claude-only.md](prompts/claude-only.md) |
| Codex | Two coders and two reviewers on the default Codex profile | [codex-only.md](prompts/codex-only.md) |
| Grok | One coder and one reviewer each for Codex and primary `claude` | [grok-lead-mixed.md](prompts/grok-lead-mixed.md) |

Each file has one complete block to paste into the lead. For a Codex or
Claude lead, edit its roster to authorize only the roles and launch commands
you want. Grok's roster is fixed and needs all three tools: Grok, Codex and
Claude Code. Use a prompt on its own for setup, or append a task to start
after READY.

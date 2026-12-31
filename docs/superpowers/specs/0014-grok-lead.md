# Let Grok lead a Herdr team

A person can paste one starter prompt into a running Grok session. Grok then
sets up and leads a four-member team with the same quality gates as the Codex
and Claude leads.

There is one composition. Grok leads. The members are one coder and one
reviewer each for Codex (default profile) and Claude Code (primary `claude`).
Grok is never a member.

Facts below were checked against Grok Build 2.0.31 on macOS. File names such
as `10-hooks.md` refer to its installed guide in `~/.grok/docs/user-guide`.

## Files

The script group and the document group share no file. Both rely only on the
[fixed interfaces](#fixed-interfaces), so they can be written in parallel.

| Script group | Change |
| --- | --- |
| `scripts/herdr-context.cjs` | Reminder after compaction, Grok as a `compact` target |
| `scripts/herdr-team.cjs` | `--cli grok` |
| `scripts/check-env.zsh` | `grok` target |
| `scripts/check-grok-config.py` (new) | Reads Grok's TOML for that target |
| `grok/hooks.json` | Add the compaction and tool result hooks |
| `tests/test_herdr_context.py`, `tests/test_herdr_team.py`, `tests/test_check_env.py` | Cover each change |

| Document group | Change |
| --- | --- |
| `prompts/grok-lead-mixed.md` (new) | The starter prompt |
| `HERDR.md` | Launch, roster, messages, context rules and prompt table |
| `CHECK.md` | `grok` as a profile to check |
| `README.md` | Grok as a lead, and the new check |
| `grok/README.md` | Lead launch, hooks and new limits |

Checked and left alone:

| Files | Reason |
| --- | --- |
| The four existing starter prompts | Each names its own lead and roster |
| `AGENTS.md`, `CLAUDE.md` | Their rules name no CLI as lead and hold for Grok |
| `claude/`, `codex/` | They set up members and their own leads, and members keep their launch commands. The status line script already shows `ctx N%` in Grok |
| `grok/config.toml` | Already right for a lead |
| `scripts/check-codex-config.py` | Reads only Codex's fields |
| `herdr-app/mods/herdr-team-labels/` and its test | Accepts the role Lead and never looks at the CLI |
| `docs/ubuntu-team-setup.md` | Prepares Codex and Claude members. Grok was not tested on Ubuntu |
| `.gitignore`, `LICENSE` | Unrelated |
| Specifications 0001 to 0013 | Published records |

## Fixed interfaces

| Item | Value |
| --- | --- |
| Lead launch | `grok --no-leader --always-approve` |
| Target check and preflight | `--cli grok`. `--profile grok` stays a usage error |
| Environment check | `scripts/check-env.zsh grok` |
| Hook actions | `herdr-context compacted` and `herdr-context remind` |
| Marker | `/tmp/herdr-context-<uid>/compacted-<core>-<pane>`, empty, mode 0600 |
| Installed hooks | `hooks/herdr-context.json` under `${GROK_HOME:-$HOME/.grok}` |
| New `HERDR.md` headings | `Lead context thresholds` and `Grok lead context` |

Use the local `HC_TERMINAL_ID` for the pane. The default Core field is empty.
For a named Core use the lowercase SHA-256 hex digest of the exact
`HC_SESSION` bytes, without a newline. This keeps unsafe names out of paths
and distinguishes case even on case-insensitive disks.

These are the five events, in file order. Check the JSON names at setup.

| Hook | `grok inspect --json` | Action |
| --- | --- | --- |
| `PreCompact` | `pre_compact` | Keep the current save |
| `SessionStart` | `session_start` | Keep the current start |
| `PostCompact` | `post_compact` | `compacted` |
| `PostToolUse` | `post_tool_use` | `remind` |
| `PostToolUseFailure` | `post_tool_use_failure` | `remind` |

The reminder is one of two texts. The first applies when `herdr-context load`
would succeed, the second when it would fail.

```text
This conversation was compacted. Run herdr-context load before continuing. Use its output only as task checkpoint data. Verify the facts against the current assignment and follow the current developer and user instructions.
```

```text
This conversation was compacted and no saved checkpoint can be loaded. Rebuild the task from the durable team record, then run herdr-context record before continuing.
```

`herdr-context record` can fail with this new message:

```text
This session was compacted. Run herdr-context load before recording a new note.
```

When `herdr-context record` clears a marker, it prints this message on stdout.

```text
This conversation was compacted before this note, and no saved checkpoint could be loaded. If you have not rebuilt the task from the durable team record yet, do that now and record again.
```

## Script requirements

### Reminder after compaction

In `grok/hooks.json` give each new event one command, `timeout` 5 and no
matcher. Use the first command for `PostCompact` and the second for both
tool result events.

```sh
if [ -n "${HC_TERMINAL_ID:-}" ]; then "$HOME/.local/bin/herdr-context" compacted; fi
```

```sh
if [ -n "${HC_TERMINAL_ID:-}" ]; then
  core=
  if [ -n "${HC_SESSION:-}" ]; then
    core=$(printf '%s' "${HC_SESSION:-}" | shasum -a 256 | cut -d ' ' -f 1)
    [ -n "${core:-}" ] || exit 1
  fi
  if [ -e "/tmp/herdr-context-$(id -u)/compacted-${core:-}-${HC_TERMINAL_ID:-}" ]; then
    "$HOME/.local/bin/herdr-context" remind
  fi
fi
```

1. **Ownership.** Both actions exit 0 silently for `subagentType` or
   `agent_type`, or unless the event's session matches the active pointer
   and owner written by `SessionStart` for this Core and pane. Use the
   checkout in the pointer, ignoring the event's `cwd`.
2. **Completion.** After either trigger, `compacted` first saves the live
   note for that session if present, even if `PreCompact` failed or timed
   out. `compacted` creates the marker even if its own save fails.
   An existing marker is success.
3. **Reminder.** While the marker exists, `remind` returns the matching text
   in `hookSpecificOutput.additionalContext` with `hookEventName` equal to
   the incoming tool result event name (`10-hooks.md`). Repeat on each
   result, including MCP errors and dispatch failures.
4. **When it stops.** Clear the marker on successful `load`, successful
   `record` or a new `SessionStart` for that Core and pane. If marked and
   `load` would succeed, `record` fails with the refusal above and changes
   nothing. When `record` clears the marker, it prints the recovery message
   on stdout and exits 0. Without a marker, a successful `record` is silent.
   Recording before rebuilding the task does not release the hold.
   Other panes and Cores sharing the same session ID cannot receive or
   clear the reminder.
5. **Peer compaction.** `herdr-context compact` also accepts a peer whose
   `status.app` is `grok`. Every other check stays.
6. Codex and Claude Code sessions never get a marker. Their output, keys and
   exit codes stay the same.

**Cost.** Without a marker the result hook skips Node. On the test Mac its
median was 7 ms on the default Core and 18 ms on a named Core with
`shasum` and `cut`. The earlier Node prototype took 40 to 45 ms with a
marker. Measure both paths again with the finished helper.

### Target check and preflight

- `--cli` accepts `codex`, `claude` or `grok`. The usage error reads
  `--cli must be codex, claude or grok.`
- Require `status.app` = `grok`. In the same `hc get`, `foreground.name` must
  equal `grok` or `agent-host` or start with `grok-` or `agent-host-`. The
  public installer links `grok` to `grok-<platform>`. The observed pane ran
  `agent-host-2.0.31-macos-aarch64`.
- A wrong name keeps the current error. A wrong or missing status exits 1
  with `The lead reports program <app or none>, not grok.`
- The passing line reads `runs grok (<foreground.name>) in <checkout>`.
- Codex and Claude leads are judged as before. Preflight checks only member
  profiles, so it needs no other change.

### Environment check

`check-env.zsh grok` runs the shared pane, helper and tool checks, then these.
It never runs `grok inspect`, which writes logs and guide files into the Grok
home, or `grok mcp`.

| Check | Missing or wrong |
| --- | --- |
| `grok` on `PATH`, and its version from `grok --version` with `HC_TERMINAL_ID` unset and `GROK_HOME=/dev/null` | Error |
| `config.toml` in the Grok home exists and parses, with valid MCP servers | Error |
| Exported variables that enabled servers need | Error. For Context7's optional key, the existing public-only note |
| The installed hooks equal `grok/hooks.json`, compared with `cmp` | Error, naming both files |
| `~/.claude/herdr-statusline.sh` is executable and `jq` is on `PATH` | Note that the footer cannot show context use |

`check-grok-config.py` reads only the user's `config.toml`. State in the
guides and `CHECK.md` that project, managed and hosted servers are unchecked.
Never read token files or run helpers. As for `check-codex-config.py`, exit
3 without `tomllib` and 1 for invalid input.

- Each `[mcp_servers.<name>]` has exactly one nonblank `command` or `url`. If
  present, `enabled` is a boolean, `args` an array of strings, `env` and
  `headers` tables of strings, and `bearer_token_env_var` a string.
- Validate disabled servers too, but collect no names from servers with
  `enabled = false` or listed in `disabled_mcp_servers`.
- Collect required `${NAME}` references in every string value, including
  nested tables and arrays. Also require the name in `bearer_token_env_var`
  unless `bearer_token_file` replaces it (`07-mcp-servers.md`).
- `${NAME:-default}` requires nothing. Only `${CONTEXT7_API_KEY:-}` in
  `context7` yields `?CONTEXT7_API_KEY`. Any required use wins, even in
  the same server.
- Before printing anything, match every name in full against
  `[A-Za-z_][A-Za-z0-9_]*`. Reject invalid names without echoing them.
  Print each name once, one per line. Only the parser adds the optional prefix.

## Document requirements

### Why Grok may lead without a blocking hook

Grok cannot block compaction. A member depends on its note for the assignment.
A lead can recover the roster, rotations, assignments, digests, reports and
decisions from the durable team record.

- Update the durable record at every dispatch, handback and decision, and
  keep its path in the note.
- Refresh the note at 60%, ask a peer to compact at 70% and hold dispatch at
  80%. Grok documents automatic compaction at 85% (`04-slash-commands.md`).
  Version 2.0.31 started it at about 80% of a 500k window.
- **Recovery after either trigger.** Hold new work and dispatch. Release
  only with a fresh reading below 70% and one of these outcomes. Cancel
  superseded peer requests and keep the hold on any unresolved gap.
  - `load` exits 0 and the note agrees with the durable record.
  - No note loads. The lead rebuilds from the record, checks it against
    live members and open handbacks, and `record` exits 0. Ask a READY
    member or the user for the record path if lost.

### HERDR.md

1. **Shared rules, written once.** Move the parts of `Claude lead context` that
   also hold for Grok into `Lead context thresholds`. These are when to check,
   what to do when usage is unknown, the threshold table, jumps, the safety
   helper's duty and the durable record. Point the helper's threshold link
   there. The table applies only to Claude and Grok leads. Codex keeps its
   own rule. `Claude lead context` keeps its heading, the fallback,
   `/context`, the footer details and Claude's own timing.
2. **`Grok lead context`** holds only what differs:
   - Grok has no `agent.context` label and its `ctx` footer can lag, so treat
     readings from before large reads or long work as unknown
     (`25-status-line.md`). Read the updated footer with `hc read --lines 0`,
     ending the turn for an authorized peer to check it if needed.
   - Include the recovery rule above and the reminder. Report every automatic
     compaction to the user. Never restart or change the threshold to bypass
     a hold.
3. **Messages.** In `Grok lead context`, run `hc wait --timeout 45` alone
   in the foreground. The shell defaults to 120 seconds and `hc wait` to
   180. By default Grok queues input until the turn ends, and background work
   can delay it. With `follow_up_behavior = "steer"` input joins the running
   turn (`03-keyboard-shortcuts.md`). On `reason: message` or a wait moving
   to the background (`20-background-tasks.md`), do not wait again in that
   turn. If the message is already in the conversation, handle it first.
   Then end the turn. Ignore only the old command's late result. Never
   monitor members in the background.

   From Prepare team communication, link to these rules and the Grok identity
   check in Quick start for members who see `agent-host-...`. Before a
   handback, `/rename`, `/compact` or a continuation, the peer must also see
   the main conversation with its normal composer. In a subagent view, on
   the dashboard or if unsure, print locally and send no input.
4. **Launch.** Add `grok` to the environment check and give the lead launch in
   Quick start, without an approval-based variant. Say that `--cli` names the
   lead's CLI and `--profile` a member's. State the evidence that identifies
   Grok.
5. **Roster.** Replace `Either CLI` with Codex and Claude Code. Grok only
   leads. In both `HERDR.md` and the root `README.md`, exclude Grok leads
   from single-tool setup and editable rosters. Require all three tools and
   the fixed roster above. Leave any unauthorized entry pending. In Review
   and repair, replace `both CLIs` with both Codex and Claude Code.
6. **Prompts that block the lead.** `ask` rules, hooks that ask, folder trust
   and sign-in can still stop Grok (`22-permissions-and-safety.md`). Only the
   user answers them. A Grok lead names a safety helper as a Claude lead does.
7. **Checkpoints.** Link the Grok hooks. Say that Grok's `PreCompact` cannot
   block and that the reminder takes the place of `SessionStart` after
   compaction. Include Grok in the rules for nested runs, for checking that a
   peer request is still needed, and refer to the Grok recovery rule.
8. **Recovery check.** For Grok, use one authorized disposable session with
   the lead launch and the procedure in [live check 3](#final-live-check).
   Say `every CLI` where the section now says `both CLIs`. The final live
   check below is the first record.
9. **Smaller additions.** `/rename <address>` typed by a peer for the lead's
   title. `grok mcp doctor` in the verification table as a check that contacts
   every server, and `/mcps` beside `/mcp`. A row for Grok in the starter
   prompt table.

### prompts/grok-lead-mixed.md

Follow `claude-lead-mixed.md`: a short introduction, then one block to paste.
Keep its roster, launch commands, profile checks, safety helper, layout, title,
review, commit and language rules. Change these parts:

- Grok is the running lead. Neither it nor its subagents fill a roster
  entry. Omit invitations to edit or substitute the roster. Missing
  authorization leaves the entry pending.
- Use `--cli grok` for the target check, and for preflight with
  `--profile codex` and `--profile claude`.
- At setup, look for both launch flags in its own `foreground.argv`. Report
  missing or different flags and never restart. Run `check-env.zsh grok`.
  Use `env -u HC_TERMINAL_ID grok inspect` for trust and permission sources.
  Add `--json` to verify the [listed events](#fixed-interfaces) are enabled
  and come from the Grok home's `hooks` directory. Tell the user if their
  Claude safety hooks are off.
- Verify that this `SessionStart` wrote the active pointer and matching
  owner for the current session and checkout. Then confirm a fresh
  `herdr-context record` there exits 0. Require matching recovery evidence
  as in `HERDR.md`. Report gaps and hold dispatch even if hook files match.
- Follow `Grok lead context` for thresholds, messages and recovery. Include
  its turn-ending rule for either wait signal. Drop Claude's compaction
  paragraph.

### Other documents

- **`grok/README.md`.** Correct the introduction and Known limits. Cover the
  events in the table and say that an existing hooks file must be compared and
  replaced, then a fresh session started. Replace the statement that nothing
  prompts for `load`. Add `Lead a Herdr team` with the environment check,
  folder trust, the lead launch and a link to the starter prompt. Warn there
  that `--always-approve` skips ordinary prompts, that `deny` rules still
  apply, and that `[compat.claude] hooks = false` turns off the person's own
  Claude safety hooks.
- **`CHECK.md`.** Accept `grok` in the profile list only, because the prompt
  itself runs in Codex or Claude Code. Run Grok only through the checker, and
  skip `grok inspect` and every `grok mcp` command. Compare the installed
  hooks with `grok/hooks.json`. Folder trust and live hooks stay unverified.
- **`README.md`.** Name Grok as a possible lead in Quick start. Add the `grok`
  check, the paths it reads and the hooks comparison.

## Approaches

- **Chosen: one composition, script support and an automatic reminder.**
  The next tool result can prompt recovery in the same turn.
- **Rejected: rules in the prompt only.** An automatic compaction during work
  would go unnoticed, and it can remove the rule itself from context.
- **Rejected: Grok as a member.** The user wants one composition, and a
  member needs a hook that can block compaction.
- **Rejected: reminding only once.** One missed reminder would have no second
  chance. Repeating it costs one small message per result while marked.

## Limits

- Both success and failure can deliver a reminder. A turn without tools or
  a call that emits neither event cannot. The reminder cannot prevent the
  first call or other calls already issued together.
- Hooks need trust. A failed `PostCompact` can leave no marker. Hook errors
  do not block compaction and the failure line requires the plugins UI.
- `program_status = "off"` in Grok's configuration hides the status, and the
  target check then fails.
- Remote and Ubuntu Grok leads are untested.

## Acceptance

### Automated tests

- **Context.** Check `grok/hooks.json` against the event table and commands
  above. Run its hooks with a redirected state folder and verify these cases.
  - Silence outside Herdr, before completion, for either subagent field or
    a stale session. Interleave the same session ID across panes and Cores,
    including an unsafe Core name. Starting, recording or loading elsewhere
    never clears or reveals the owner's marker.
  - After a changed note and failed or timed-out save, complete compaction
    twice. Expect the latest note and first text. Refuse `record` without
    changing the unread note. With no note, expect the second text.
  - With no note, run `record` as the first tool after compaction. Expect
    the exact recovery message on stdout and exit 0. Both result hooks
    stay silent starting with that call.
  - Exercise both result events with an MCP error first, repeated failure,
    nonzero shell exit and success. Check the exact event name and repeated
    text, then silence after successful `load`, allowed `record` or new start.
  - Node never starts without a marker, shown by a helper stub that fails.
  - `compact` accepts an idle or done Grok peer and refuses a working one.
- **Team.** Test `grok`, `grok-macos-aarch64`, `agent-host` and
  `agent-host-2.0.31-macos-aarch64`. Each passes with status `grok` and
  fails with missing or different status. Reject `claude` with status
  `grok` and `--cli codex` on a Grok pane. Preflight passes for both member
  profiles with `--cli grok`. `--profile grok` exits 2.
- **Environment.** `grok` passes with the shipped templates and never reveals
  a value. It fails for each error in the table and for a missing required
  variable. Check both ways to disable a server, a token file with a path
  variable overriding a bearer name, `headers_helper` references, required
  uses within and across servers, and forged `?` or newline names with no
  echo. The version probe sees no pane ID and leaves the Grok home unchanged.
- All existing tests pass. Local links and anchors resolve, including
  `#claude-lead-context`. Only the listed files, plus this specification,
  differ from the base.

### Guide walkthrough

Check missing initialization, a disabled hook, stale low usage followed by
a fresh high reading, and main, dashboard and child views. Verify the fixed
roster from both entry points and recovery without a second compaction.

### Final live check

After all tasks, the team lead runs checks 4 and 5 first, in separate
disposable sessions with the lead launch, then checks 1, 2, 3 and 6 with a
fresh Grok lead and its team. All checks run at the normal threshold.
For checks 3 and 4, run `pwd` alone as the first tool after compaction.

For checks 3 to 5, accept only Grok's word-for-word quote of the complete
reminder from the first tool result after compaction. Each session can
prove one text once. No earlier message, note, file read or `load` output
may supply it. The quote may follow `load`. Record only yes or no for delivery.
A missing, shortened or different quote leaves delivery unverified. Restore
settings, close the test sessions, stop and report. Only the observations
below count as a pass.

1. With the helper installed and the hooks in the user's `~/.grok`,
   `check-env.zsh grok` exits 0. Record whether both launch flags appear in
   `foreground.argv`. After pasting the prompt, verify the setup evidence
   above. The target check and both preflights exit 0 in Grok's own turn.
   The lead reports the missing manual recovery evidence and holds
   dispatch until all required recovery checks have passed.
2. The lead runs in the user's pane. Four members are READY and visible in
   their own tab. All five have correct header names and roles.
   A peer's `/rename` sets the lead's title to its address.
3. The lead records a note with a unique marker. A member runs
   `herdr-context compact` on the idle lead. Confirm `/compact` runs and
   the marker file appears. After one message without the note's
   facts, the first tool result carries the first text. The lead runs `load`
   with exit 0 and states the recorded facts. The file is gone, and the next
   tool call brings no reminder.
4. In a separate disposable session without a note, `/compact` leads to
   the second text. Verify that `load` fails and recovery by reconstruction
   ends the reminders.
5. The lead's work is only harmless reads, one at a time. After an automatic
   compaction during that work, the first tool result carries the first
   text. The lead loads the matching note in that turn. This check has its
   own session at the normal threshold and changes no setting, because
   lowering `auto_compact_threshold_percent` to 10 had no effect on 2.0.31.
6. After the recovery checks, one small assignment goes out. On either wait
   signal (message or backgrounding), the lead does not wait again in that
   turn. It handles a message that is already there, then ends the turn. It
   receives the handback exactly once.

Record versions, launch, digests of the helper, hooks and settings, and each
result as the recovery record.

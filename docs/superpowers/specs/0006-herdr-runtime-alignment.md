# Herdr runtime alignment

Each Herdr Core must recover only its own task notes. The offline check
must distinguish a public Context7 launch from a missing required credential.
The [team guide](../../../HERDR.md) and Starter prompt must protect the
person's input, launch choices and running terminals.

## Scope and approaches

Keep the direct interactive macOS workflow. Limit changes to the checkpoint
helper, offline checker and parser, matching documentation and small offline
regression tests. Keep the existing CLI, hooks and profiles. Exclude new
aliases, installs, live launches, production Core tests and layout changes.

- **Extend the existing hashed keys.** Include the inherited Core name in
  named state keys. Use this approach to reuse the private directory checks
  and preserve default sessions. Named sessions need fresh initialization
  because old shared files cannot establish ownership.
- **Separate directories per Core.** This also isolates notes and makes them
  easier to group, at the cost of extra path and permission checks.

## Requirements

1. **Checkpoint ownership.** Isolate the active pointer, owner, live note
   and saved note by nonempty `HC_SESSION` throughout start, record, save,
   restore and peer checks. Keep default Core keys and pointerless legacy
   lookup unchanged. Never adopt or clear ambiguous shared state for a
   named Core. Without valid named initialization, refuse recording and
   loading, block saving and peer compaction, and emit no restore prompt.
   Document starting a fresh named CLI with the updated helper and trusted
   hooks, verifying `SessionStart` and recording a new note before compaction.
2. **Offline preflight.** Remove `HC_TERMINAL_ID` only from nested Codex and
   Claude version probes. Keep the parent helper checks. Reject empty and
   whitespace-only commands and URLs in every supported transport. For the
   effective `context7` stdio entry in the [Codex template](../../../codex/config.toml)
   (`npx -y @upstash/context7-mcp`), allow an absent forwarded
   `CONTEXT7_API_KEY` with a public-only notice. Classify each reference
   before combining names so any required use of the same key still wins,
   including HTTP and explicit Claude placeholders. Keep GitLab
   strict and skip disabled servers' credentials. Report names and status
   only. Separate optional tool hints from checks of enabled executables on
   the actual launch route and from authenticated service checks.
3. **Wait and send.** Put every `hc wait` in its own tool call. End the call
   on return. For `reason: message`, process the possibly delayed next input.
   For `reason: timeout`, check progress separately before waiting again.
   Waiting on a plain shell normally waits for exit. Use `hc get` and
   `hc read --lines 0` to confirm the intended foreground CLI and empty
   composer before onboarding. Before dispatch, READY or handback, verify
   the recipient and inspect current status and visible input. A finite
   draft hold cannot establish safety. If inspection is unavailable or a
   draft, queued input or dialog makes delivery unsafe, defer dispatch or
   print the reply and report pointer in the sender's pane for collection.
   Never force delivery or bypass a prompt. Check status, screen and
   acknowledgments after uncertain sends. Retry only on confirmed non-delivery.
4. **Authorization and display.** Preserve the four-member starter, native
   titles, pins, shared split, pane names, roles and team visibility. Honor
   each edited Claude entry independently for permission bypass and label
   telemetry. Never restore removed options. To move a live member, park
   it, verify survival, then keep it at the verified destination. Closing
   its pane ends the terminal. For a temporary Pixel HQ overlay, guard all
   side effects with `checking()`, require a passing `herdr-app check` after
   each change and preserve the existing guarded name merge. Verify overlay
   state before toggling `mod.open`. Close only the overlay opened for this
   task by verified identity. Confirm closure and pane mapping with
   `herdr-app status` and `herdr-app ls`. Inspect a fresh screenshot.

## Acceptance

- Run repeatable offline tests with project tools, isolated scratch, fake
  identities and stubs. Interleave two named Cores and the default Core at
  the same address, checkout and CLI session ID with different notes.
  Exercise checkout subdirectories and both hook formats. Each reloads only
  its own saved marker after compaction. Restarting one leaves the others
  intact. Check legacy default recovery and refusal of ambiguous named state,
  including both block responses and zero key deliveries. Repeat with
  distinct session IDs to expose owner collisions.
- Verify both version stubs see no pane ID while the checker still detects
  the pane. Test blank and valid transports in both formats. Expect exit 0
  for otherwise valid public, keyed and disabled cases and 1 for invalid
  transports and missing required names, including mixed uses of one key.
  Check diagnostics for the public notice and absence of fixture values.
- Check that the upgrade instructions for a named Core cover a fresh CLI
  session with the updated helper and trusted hooks, verification of
  `SessionStart` and a new task note before compaction.
- Verify that the guide distinguishes optional tool hints, checks of enabled
  server executables on the actual launch route and authenticated service
  checks.
- Review every wait and send example, edited rosters with either or both
  opt-ins removed, and the park and overlay instructions against the installed
  manuals and command catalog. Verify these procedures offline without live
  keys, app actions, user configuration writes or secrets. Check links,
  `git diff --check` and design, implementation and example comments on each
  new or changed code structure and method.

## Platform evidence

Context7 returned Core 0.1.20 and app 0.1.18. The installed manuals, help and
command catalog govern this workflow. The [Core 0.1.23 manual](https://github.com/herdrdev/herdr-core/blob/v0.1.23/crates/herdr-core/src/SKILL.md)
confirms wait delivery and bounded draft protection. The
[app 0.1.21 manual](https://github.com/herdrdev/herdr-app/blob/v0.1.21/src/SKILL.md)
and [command catalog](https://github.com/herdrdev/herdr-app/blob/v0.1.21/docs/commands.md)
confirm check-time execution, parking and overlay behavior.
[Upstash's MCP requirements](https://github.com/upstash/context7/blob/master/packages/mcp/README.md)
describe the optional key. The [earlier launch checks](0003-team-launch-environment.md#evidence)
record a successful keyless public lookup with the local profile.

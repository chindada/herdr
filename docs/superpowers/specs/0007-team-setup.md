# Verify local team launches and label Pixel HQ panes

A lead can start in one folder, change checkout and see another space on
screen. The Core can also lack tools or exports available in a login shell.
Give the lead one local target check, one preflight per launch profile and
a reusable way to label verified Pixel HQ panes.

## Scope and choices

Use a small repository helper with a read-only target check shared by
preflight. Reuse the [offline checker](../../../scripts/check-env.zsh) and
[Codex parser](../../../scripts/check-codex-config.py) to keep one set of
profile rules. Direct probes avoid login startup side effects when possible.
A personal overlay costs one installation but avoids writing a mod per team.
The app's `pane.rename` command lacks a Pixel HQ role argument.

Limit changes to these tools, isolated tests and usage in the
[team guide](../../../HERDR.md), Starter prompt and relevant setup docs.
Preserve standalone offline commands, exit codes and optional notices.
Keep manual, prepared-shell, remote and guide-only workflows. Exclude
native app changes, agent launches, permission changes, automatic installs,
layout management and changes to checkpoint recovery.

## Verify the target

1. Run from the lead's target checkout. Take the expected lead address,
   CLI, absolute checkout and local space ID. Resolve the helper from the
   verified Herdr source independently. The target, `pwd -P` and live
   `foreground.cwd` from `hc get -- "$HC_TERMINAL_ID"` must resolve to
   the same directory.
   Match the expected address to the caller and returned live address.
   Verify the foreground CLI. Report the lead, parent, Core identity from
   `hc server status`, physical target, launch `cwd` and space folder.
   Warn on historical folder differences without changing the target.
2. Resolve the intended local space independently of desktop focus before
   running the check. Require its explicit ID in the lead's `herdr.space`
   and exactly one local `herdr-app ls` space with one pane for that lead.
   Use the active inventory (`spaces`, excluding `recent`) and local machine
   marker (null or unset). Ignore space names when matching IDs.
   Match the tab label when present. Show space name, ID, machine, lead tab
   and pane alongside the displayed space, tab and focused pane from
   `herdr-app status`. A different displayed space warrants a warning
   once intent is resolved. Keep the verified IDs and checkout across
   probes without changing focus or the displayed space.
3. Resolve any ambiguity before launch. Return nonzero before probing if
   target evidence is missing, malformed, remote, ambiguous or conflicting.
   Identify the discrepancy and direct the lead to resolve the target
   or use the manual route. Never follow a focus
   change, move a pane, or read or control unrelated sessions.

## Check one launch profile

- Accept `codex` with optional `--profile NAME`, `claude` or `claude-k`.
  Keep the same `CODEX_HOME` or selected `CLAUDE_CONFIG_DIR`, settings
  file if supplied, and explicitly chosen nonsecret overrides across
  attempts. Preserve each role's permission and telemetry choices.
  First run the checker by absolute path directly via `hc exec --cwd`
  in the target directory. Verify child cwd and executable paths.
- Every team probe, including direct non-PTY `hc exec` without
  `HC_TERMINAL_ID`, must verify that `~/.local/bin/herdr-context` is
  executable, matches `scripts/herdr-context.cjs` byte for byte and
  resolves to the same file via the child's PATH. Keep the pane ID unset
  for nested version probes and preserve standalone checker behavior.
- Use the effective base and profile settings. Check enabled stdio
  executables, Dart on the child PATH for Dart profiles, and enabled or
  task-required Claude LSP tools. Accept explicit requirements for tools
  outside the checker's inventory. Resolve tools without starting servers.
  Skip disabled tools. Warn on optional gaps. A skipped parser blocks
  verification if the route depends on its results.
  Check exported nonempty credentials in the child. A required use of
  `CONTEXT7_API_KEY` overrides the public template's optional use.
- On missing requirements, retry through an approved executable login
  shell with fixed code such as `/bin/zsh -lic 'exec "$@"' herdr-member`.
  Pass literal argument arrays after `--`. Keep data out of shell code.
  Repeat `hc exec` on that route. For login or terminal-dependent startup,
  repeat the checks with a short non-agent `hc run --rm --no-notify --cwd`
  PTY probe on the same route. Verify TTY presence. Do not select a
  route on partial results, changed identity or a failed required PTY.
  Bound probes. A run timeout can leave a live probe. Report its address
  if known and stop without relaunching or touching other terminals.
- Report each attempt, missing items, credential names with `set` or
  `unset`, and the passing Core, cwd, wrapper, absolute CLI, profile and
  overrides needed to reproduce it. Suppress raw startup, configuration
  and error output. Keep credential values in the environment only.
  Return zero only for a verified route. Otherwise give the next check,
  including same-shell revalidation for missing exports. MCP connectivity,
  authentication, launch authorization and post-launch checks stay separate.

## Label Pixel HQ panes

- Ship one optional `"place": "none"` personal overlay. Document installation
  without replacing an existing mod. Feed it a single-use JSON request
  under `appHome()` listing a unique request ID, space, tab, pane, terminal
  and role. Guard all side effects with `if (checking()) return;`.
  Require a passing `herdr-app check` after each change. Verify the
  installed header contract before use.
- Use `writeTextFile` to change `pending` to `claimed` with the exact raw
  request as the expected snapshot. Only the successful claimant may
  proceed. Never delete the request or replay a claimed or finished ID
  after reopening or reloading.
- Match every row against the authorized roster and current local pane
  mapping from `spaces()` and `panes()` before labeling. Reject the batch
  for duplicates, stale mappings, unrelated panes or unknown roles.
  Set only the verified terminal address as name and its assigned
  `Lead`, `Coder` or `Reviewer` role.
- Read `pixel-hq-names.json` under `appHome()`. Only absence means empty.
  Keep persisted entries, add live-only entries from `shared("pixel-hq.names")`
  and preserve unrelated fields. Pass the exact raw snapshot as
  `writeTextFile`'s expected value. On a stale write, reread, revalidate and
  rebuild with a bounded retry. Publish with `setShared` only after success.
- Conditionally replace the claimed snapshot with a readable result
  for that ID and a secret-free reason. Record
  `applied` after persistence and publication, `rejected` on validation or
  write failure before persistence, or `partial` if publication fails or
  remains uncertain after persistence. Treat a stranded claim or missing
  result as unresolved and stop for inspection.
- Follow [Show the team](../../../HERDR.md#show-the-team). Inspect status
  before toggling `mod.open`, open only if absent, verify identity and close
  only the same overlay opened for this operation if still present. Verify
  closure and mapping. Stop on uncertainty. Retain manual header editing,
  native titles and fresh screenshot verification of headers and team panel.

## Acceptance

Use isolated scratch, synthetic profiles, command stubs and a fake mod API.
No tests may use real agents, desktop state, credentials or network services.

1. Pass a symlink-equivalent checkout with stale launch and creation
   folders. A different displayed space must only warn for a resolved
   target, with no redirection or mutation. Fail wrong address, CLI, cwd,
   target space, machine, duplicate pane, missing foreground and broken
   app output. Assert no unintended calls.
2. Exercise all profiles, direct success, login recovery, PTY disagreement,
   timeout, required and disabled tools, missing Dart, public and required
   keys and hostile quoting. Assert exact argv, exit results, actionable
   diagnostics and no fixture secrets on either stream. Without a pane ID,
   reject absent, stale and shadowed helpers and accept a matching helper.
   Verify nested version isolation and run existing offline tests unchanged.
3. Exercise check mode, absent and corrupt files, mixed live and saved
   entries, repeated application, remapped panes, stale writes and failed
   publication. Assert one winning claim, all three results with matching
   IDs and safe reasons, and no replay on reload even after partial failure.
   Verify ordering, preservation and safe handling of existing
   or changed overlays. Check guide examples, links, whitespace and design,
   implementation and example comments on changed structures and methods.

## Platform evidence

Context7 supplied Core 0.1.20, app 0.1.18 and Node.js subprocess guidance.
Use the installed manuals, help and command catalog for exact behavior.
The [Core 0.1.23 manual](https://github.com/herdrdev/herdr-core/blob/v0.1.23/crates/herdr-core/src/SKILL.md)
distinguishes live cwd and probe lifetimes.
[Node.js child processes](https://nodejs.org/api/child_process.html)
support direct argv execution. The [app 0.1.21 guide](https://github.com/herdrdev/herdr-app/blob/v0.1.21/defaults/AGENTS.md),
[commands](https://github.com/herdrdev/herdr-app/blob/v0.1.21/docs/commands.md)
and [mod API](https://github.com/herdrdev/herdr-app/blob/v0.1.21/defaults/herdr.d.ts)
cover check mode, toggles and conditional writes. The installed
`mods/company-pane/main.js` supplies the pane-keyed name and role schema.

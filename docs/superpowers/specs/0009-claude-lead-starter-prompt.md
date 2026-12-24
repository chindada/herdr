# 0009. Choose a starter prompt for the running Herdr lead

## Outcome and approach

Keep [Starter prompt](../../../HERDR.md#starter-prompt) as a chooser with
relative links to `prompts/codex-lead.md` and `prompts/claude-lead.md`.
An abbreviated Claude variant saves repetition but makes the user combine
instructions. Give each lead one complete English block to paste once.
Keep shared procedures in `HERDR.md`. Limit optional `README.md` edits to
the starter wording. Leave runtime behavior and the current team unchanged.

## Requirements

1. Keep the running lead. Each block resolves the supplied guide, then a
   local `HERDR.md`, then the [canonical guide](https://github.com/chindada/herdr/blob/main/HERDR.md).
   Preserve the meaning of the Codex starter, including one coder and
   one reviewer each for Codex and Claude.
2. For a running primary Claude lead, use `--cli claude` for both target
   and preflight. Preflight each requested profile separately and use its
   passing route with the same verified `$HOME/.local/bin/claude` executable,
   independent of shell aliases. Start each role rotation in table order.

   | Preflight | Launch environment | Members |
   | --- | --- | --- |
   | `--profile claude` | `CLAUDE_CONFIG_DIR="$HOME/.claude"` | One coder, one reviewer |
   | `--profile claude-k` | `CLAUDE_CONFIG_DIR="$HOME/.claude-k"` | One coder, one reviewer |

   [Claude Code documents the directory override](https://code.claude.com/docs/en/env-vars).
   Locally, the executable shared by [both profiles](../../../claude/README.md#2-profile-aliases)
   resolves to Claude Code 2.1.358.
   The [Herdr helper](../../../scripts/herdr-team.cjs) maps each profile to
   its directory.

   Use a separate terminal for each roster entry. Before reuse and after
   launch, verify and record the member's effective `CLAUDE_CONFIG_DIR` from
   reliable evidence, such as the top-level launch `argv` in `hc get`.
   Role and `foreground.argv` do not identify the profile. Never match a
   member to the other profile's entry or count one terminal for two entries.
   If a member's profile is unknown or ambiguous, preserve its session,
   report it, and leave every entry it could fill pending.

   Both profiles count as one CLI for review eligibility. When the roster
   authorizes only Claude, two distinct eligible nonauthor Claude reviewers
   satisfy the [review gate's](../../../HERDR.md#review-and-repair) reviewer
   requirement, even if Codex is installed. Do not report this as cross-CLI
   coverage. When the roster authorizes both CLIs, keep the guide's rule for
   a reviewer on a different CLI from the original author.
3. Show `HERDR_STATUSLINE_LABELS=1` and `--dangerously-skip-permissions`
   independently on each Claude entry. Honor removed roles and options,
   including clearing inherited label opt-in when omitted.

## Acceptance scenarios

- **Choose either lead.** Both links resolve. Each file has one copyable
  block that works without the other file. With no authorized roster,
  the lead waits for approval. Removing an option affects only that entry.
- **Paste without a task.** Reuse matching members and launch only missing
  authorized children. In the Claude roster, a live `claude` coder does
  not fill the `claude-k` coder entry, so launch that missing member if
  authorized. A live coder with an unknown profile
  is preserved and reported, and each coder entry it could fill stays
  pending. The same applies to reviewers.
  Check safe sends and waits, the print-only fallback
  and READY fields `terminal=`, `role=`, `space=` and `cwd=`. Verify pinned
  panes, requested layout, native titles and Pixel HQ names and roles.
  Check reports, checkpoints and recovery evidence for each effective
  configuration, then stay interactive.
- **Append a task.** Begin after assigned members are READY. Preserve
  independent coder and reviewer rotations, single-editor assignments,
  specification, plan and review gates, and read-only original-author
  confirmation outside both rotations. With only Claude authorized, two
  distinct eligible nonauthor Claude reviewers meet the reviewer requirement
  with or without Codex installed, and no cross-CLI coverage is claimed.
  With both CLIs authorized, at least one reviewer uses a different CLI from
  the original author. Retain the guide's language and
  cross-repository rules. Only the lead may commit with user authorization.
  Pushing requires separate approval.

Run independent work in parallel where permitted. Batch implementation
checks once after all implementation tasks finish.

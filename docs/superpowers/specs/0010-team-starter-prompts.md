# 0010. Choose a Herdr starter by lead and team

## Outcome and scope

Keep [Starter prompt](../../../HERDR.md#starter-prompt) as a chooser table
with relative links to four files in `prompts/`. Retaining the old filenames
would preserve direct links but leave the team composition unclear. Use
consistent names and update current references. Preserve historical documents.

| File | Running lead | Coders and reviewers (two per role, in roster order) |
| --- | --- | --- |
| Rename `codex-lead.md` to `codex-lead-mixed.md` | Codex | Existing Codex and Claude pair |
| Add `claude-lead-mixed.md` | `claude` or `claude-k` | Codex and primary `claude` |
| Rename `claude-lead.md` to `claude-only.md` | `claude` or `claude-k` | `claude` and `claude-k` |
| Add `codex-only.md` | Codex | Two Codex members on the same default profile |

A Claude lead uses the same block on either profile and fills no roster entry,
including one for its own profile. The lead's profile never changes a member's.

## Requirements

1. Give each file one complete English block to paste into the running lead.
   Resolve the supplied guide, local copies, then canonical `HERDR.md`.
   Match target and preflight `--cli` to the lead. Preflight each authorized
   `--profile` separately, including the applicable Codex Dart probe.
2. Preserve `codex --yolo --no-daemon`, verified Claude executables and explicit
   `CLAUDE_CONFIG_DIR` values, `HERDR_STATUSLINE_LABELS=1` and
   `--dangerously-skip-permissions`. Honor each entry's authorization and
   removed options. Keep existing safeguards and omit aliases by default.
3. In `HERDR.md`, guide every Claude role and profile to prefer appropriate
   native read, search and edit tools and simple direct commands. Avoid
   unnecessary nested shells and chains. Retain required launch wrappers.
4. Every lead, on either CLI, assists when a Claude Code shell safety prompt
   blocks a member. During setup, a Claude lead also designates one verified
   READY member from the existing roster as its safety helper for when the
   lead itself is blocked. It briefs the helper, then records and reports the
   helper's actual address. If the helper becomes unavailable, it designates
   another. With no READY member, it reports the duty as pending and the user
   remains the fallback.
   - The duty adds no role, roster entry, launch option or permission. It is
     not an assignment, moves nobody in a rotation and grants no lead authority.
   - The safety helper acts when an authorized status check, such as the one before
     a handback, or the user shows that the lead is blocked. It does not poll.
   - Whoever assists reads the blocked pane only with existing read-only
     authorization. Otherwise they report the visible status and ask the user
     what the prompt shows.
   - They report the warning, the affected command with secrets omitted, safe
     independent alternatives and the decision needed from the user. A lead
     tells the user directly. The safety helper prints this in its own pane.
   - Only the user answers the prompt. Nobody else approves or rejects it,
     sends keys or messages to the blocked pane, retries the blocked command,
     bypasses a control or expands permissions.

Put the shared procedure in `HERDR.md` and explicit directions for requirement 4
in all four blocks. Change the two existing blocks only for these directions
and the wider choice of Claude lead profile.

Claude Code evaluates [compound commands](https://code.claude.com/docs/en/permissions#compound-commands)
by subcommand. [Permission modes](https://code.claude.com/docs/en/permission-modes)
can still require approval. With Claude Code 2.1.358, Codex 0.180.0 and
`hc` 0.1.23 installed locally, retain the [existing role rules](../../../claude/README.md#roles-and-preferences)
and leave settings unchanged.

## Acceptance cases

- Each link opens the matching starter. Setup alone stays interactive.
  Appended work waits for READY. Keep safe communication, layout, native
  titles and checkpoint recovery per configuration. A print-only helper
  leaves the Claude lead title pending without interrupting work.
- A `claude-k` lead uses either Claude starter. It does not count as the
  `claude-k` member, and mixed Claude members stay on primary `claude`.
- After setup, a Claude lead's report names one of the existing READY members
  as safety helper by address. Member commands, roles and rotations are unchanged.
- **Blocked member.** Any lead reports the prompt and a safe alternative to
  the user, leaves the dialog alone and continues independent work.
- **Blocked Claude lead.** The safety helper reports from its own pane and
  continues its assignment. Without read access, it reports the status and asks
  the user.
  Other members print their handbacks. The lead resumes after the user answers.
- Reuse only verified matches. Four default-profile Codex entries map to
  four distinct live terminals. Preserve separate, stable role rotations
  and original-author confirmation outside them. Require two independent
  eligible nonauthor reviewers. Only when both CLIs are authorized must
  one reviewer use a different CLI from the author.
- Run useful checks separately from optional cleanup. Defer cleanup if it
  needs approval. Report warnings and affected commands with secrets omitted.
  Continue permitted work without bypassing controls or forcing execution.

Draft documentation in parallel with one checkout editor. Batch product
checks once after integration. Leave the runtime and team unchanged.
Do not create commits.

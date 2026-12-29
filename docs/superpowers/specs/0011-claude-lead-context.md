# 0011. Keep Claude leads within context in Herdr

## Outcome and decision

Give a Claude lead time to checkpoint and hand over before it exhausts
context. One reported lead incident ended in manual recovery after repeated
context errors. The cause and any link to roster composition remain unknown.
The [current procedure](../../../HERDR.md#context-checkpoints) depends on a
safe pause. A long working turn can miss that pause, and the
[peer helper](../../../scripts/herdr-context.cjs) refuses a working or
errored pane.

- **A. New Claude leads only (selected).** Coordinate earlier and enable
  Claude Code's native automatic fallback per launch. This covers the lead's
  long turns with limited scope. Summaries can lose detail and a save can
  fail, so keep manual recovery and a durable task record.
- **B. All Claude roles.** Members would gain the same fallback, at the cost
  of changing coder and reviewer behavior and expanding verification.
- **C. Manual only.** Keeps timing under team control but leaves the same
  gap when a turn runs past the last safe stop.

Apply A to both `claude` and `claude-k` leads with either the
[mixed starter](../../../prompts/claude-lead-mixed.md) or the
[Claude-only starter](../../../prompts/claude-only.md). Keep the shared
procedure in [HERDR.md](../../../HERDR.md) and point both starters and the
[Claude setup guide](../../../claude/README.md#3-configuration) to it.
Retain [0004](0004-context-management.md) for Codex and all members.
Leave their launches, roles and reminders, ordinary Claude sessions,
the [shared template](../../../claude/settings.json), installed settings,
permissions and label opt-in unchanged.

## Activation and evidence

1. Offer A at [launch](../../../HERDR.md#quick-start), before pasting a
   starter. Use the assigned checkout, verified executable, original
   controls and explicit [profile directory](../../../claude/README.md#2-profile-aliases)
   (`CLAUDE_CONFIG_DIR`). For a new authorized lead without a settings flag,
   add `--settings '{"autoCompactEnabled":true,"idleCompaction":false}'`.
   The template disables idle compaction through the automatic setting,
   so explicitly keep idle off.
   Never persist this change, toggle `/config`, forward the override or run
   [`/autocompact <size>`](https://code.claude.com/docs/en/model-config#set-the-auto-compact-window),
   which saves to user settings. Do not touch a one-time 400K prompt. Tell the
   user that **Apply** and **Keep** can save settings and closing changes none.
2. Keep one effective [session override](https://code.claude.com/docs/en/settings#change-a-setting-for-one-session).
   Preserve any required role settings in full. Never stack flags or
   discard protections. The [preflight helper](../../../scripts/herdr-team.cjs)
   accepts an absolute settings path only. If composition cannot be
   verified, keep the original route. Respect managed policy, explicit
   user restrictions and [environment controls](https://code.claude.com/docs/en/env-vars)
   including `DISABLE_AUTO_COMPACT` and `DISABLE_COMPACT`. The latter also
   blocks manual compaction.
3. At setup, verify the actual pane, profile, route, effective automatic
   and idle values, applicable controls, trusted hooks, current-session
   initialization and fresh note. Record the effective auto-compact window
   or `unknown`. Bare `/autocompact` opens a dialog, so leave it to the user.
   Claim protection only for a window whose matching disposable checks have
   passed. Otherwise report its trigger as unverified. Arguments and a settings
   source listing alone show intent. Report disabled, conflicting or unknown
   protection and the reason. Use the manual safeguards where permitted
   and verified. If hooks or recovery are unsafe, preserve state, suspend
   dispatch and involve the user.
   Pasting a starter into a running lead changes no settings. Preserve the
   session and never restart it or bypass a control to enable A.

Context7 returned current Claude Code documentation without an exact
version match. The installed [2.1.358](https://code.claude.com/docs/en/changelog)
exceeds the documented minimums for
[idleCompaction](https://code.claude.com/docs/en/settings-reference#idlecompaction)
(2.1.290) and [blocking hook failures](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails)
(2.1.295). Verify [automatic compaction](https://code.claude.com/docs/en/settings-reference#autocompactenabled)
on the installed route before relying on it.

## Lead decisions during work

Check at setup, before dispatch, on handback and around long work or
large reads. Keep existing recipient checks. Use current `agent.context`
from `hc get`. If absent or stale, read the visible `ctx` footer via
`hc read --lines 0` where authorized.
The [footer](../../../claude/statusline.sh) uses Claude's reported
[percentage](https://code.claude.com/docs/en/statusline#context-window-fields),
based locally since 2.1.336 on the auto-compact window when enabled and
the context window otherwise. Convert remaining context to used. Exclude
quota. Use [`/context`](https://code.claude.com/docs/en/commands) only at
the safe idle boundary below.

| Used | Cumulative action for the Claude lead |
| --- | --- |
| 60% | Refresh the note and durable report pointers. Bound further reads. |
| 70% | Arrange coordinated compaction at the next safe stop. Refresh the note, request a peer and end the turn there. |
| 80% | Suspend new dispatch immediately. Limit work to preserving state, collecting pending results and recovery. |
| 90% | Alert the user immediately with the risk, recovery status and any action needed. Keep dispatch paused. |

Apply every crossed action on a jump. These thresholds govern team action.
Claude controls [native timing](https://code.claude.com/docs/en/model-config#context-window-and-auto-compaction)
and can compact before anyone observes 90%. On resume, report every
automatic recovery to the user, even when no alert came first.
If no reliable reading remains, report unknown, refresh state,
retain any hold and seek a safe reading before further large work. Escalate
an unusable prompt or limit error immediately regardless of percentage.

Brief the [existing safety helper](../../../HERDR.md#claude-code-tool-use)
to flag missed thresholds during already authorized contact or on user
notice. No polling, new role, rotation change or extra permission. Follow
[communication safeguards](../../../HERDR.md#prepare-team-communication).
Print locally when contact is unsafe or print-only. Alert the user at 90%
or on failure. Only the user answers dialogs. If the helper is unavailable,
the lead designates another verified READY member or involves the user.
Observation alone never authorizes typing.

## Checkpoint and recovery

- Run `herdr-context record` in the assigned checkout at task start and
  after decisions, checks and handoffs. Keep the private note within 2,048
  bytes with scope, candidate SHA-256, next action and durable record path.
  Keep both ordered rotations, original authors, editor, assignments,
  pending dispatches, acknowledgments, any outstanding peer compaction
  request, outstanding and collected reports, decisions and blockers in that
  durable record. Exclude secrets and transcripts.
- Keep [PreCompact](https://code.claude.com/docs/en/hooks#precompact)
  synchronous for manual and automatic triggers. Save only the current
  session's matching note. Preserve `decision: "block"` for missing notes,
  ownership or checkout mismatches and save errors, and `onFailure: "block"`
  for missing, failing or timed-out helpers. A blocked automatic attempt
  can leave context full or surface a request error. Report and suspend
  dispatch until safe recovery.
- For manual recovery, pause routine sends. Only an authorized peer with
  a current request follows [Context checkpoints](../../../HERDR.md#context-checkpoints).
  Verify identity, same machine and space, accessible checkout, hooks,
  ownership and fresh note. Wait for the turn to end, recheck status,
  screen and whether automatic recovery already superseded the request.
  If still needed, run `herdr-context compact <peer>` alone. The lead must
  be idle or done with empty input and no draft, queue or dialog. Check
  completion and readiness. Report the result with one safe continuation
  only if needed. For print-only recovery, arrange user resumption. Inspect
  ambiguous delivery and retry only confirmed non-delivery. Report failures.
  Never force keys. Leave unsafe panes and replacement decisions to the user.
- After either trigger, cancel stale peer requests in the durable record. Require
  [SessionStart](https://code.claude.com/docs/en/hooks#sessionstart) with
  `source: "compact"` and actual `herdr-context load` exit 0 in the same
  session and checkout before continuing. Compare the note as data with
  current instructions, candidate digest, next action, task record, live
  turns and handbacks. Stop and report missing or contradictory evidence.
  Reconcile uncertain delivery before resending, collect each result once
  and preserve both queues and the sole editor. Before resuming dispatch,
  refresh the note and verify usage below 70%. New, resumed, cleared or
  forked sessions need fresh initialization and a new note.

## Acceptance

Run one combined verification after all implementation tasks, outside active team
panes. Record [recovery evidence](../../../HERDR.md#verify-checkpoint-recovery)
per profile, including operator, versions, model, effective auto-compact
window or `unknown`, route, controls, helper, hook and settings digests,
commands, exits and observations. Reuse only matching evidence. Record
unavailable checks as blocked.

1. Inspect both profiles with both starters, unchanged member and Codex
   routes, opt-in labels, permissions and persistent files. Exercise an
   existing lead without A, competing settings, forced idle, disabled
   compaction, absent hooks and unknown profile. None may imply protection.
2. Use separate authorized disposable interactive Herdr leads for `claude`
   and `claude-k`. In each verify identity, checkout, startup, both hooks,
   automatic on and idle off. Record a unique marker, task, next action and
   pending work. Drive bounded, nonsecret active work to genuine native
   compaction. Observe `PreCompact` with `trigger: "auto"`, save, completion,
   compact start, successful load, exact recovery and a ready pane without
   supplying the recorded facts again. Idle also reports `auto`. Exclude
   idle, manual and synthetic events as proof. Repeat separately with the
   manual peer procedure and `trigger: "manual"` on both profiles.
3. In isolation, missing notes, wrong ownership or checkout, failed saves
   and helper errors or timeouts must block compaction. Missing load or
   stale recovery data must prevent dispatch. Walk through threshold
   boundaries, a jump from 59% to 91%, native compaction with no prior alert,
   footer-only and unknown readings, unsafe input, unavailable helpers and
   automatic recovery racing a peer request. Verify the user notice on resume
   and no duplicate dispatch, lost handback or queue reset.

Open choices are how to supply one verified override alongside existing
role settings and how to bound and observe the disposable trigger.
Accelerate disposables only, with an authorized per-launch control such as
[`--autocompact <tokens>`](https://code.claude.com/docs/en/cli-reference#cli-flags).
It changes no saved setting but overrides managed window settings, so use it
only where policy allows. An active automatic run that meets step 2 at a
supported smaller window passes functional acceptance for that window only.
No full-size run is required. Without matching evidence, record the
production window's trigger as unverified and report that at setup. A
different window, model or route cannot establish untested production behavior.

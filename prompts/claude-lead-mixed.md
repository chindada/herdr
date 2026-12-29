# Claude lead with a mixed team

Paste this block into a running Claude lead using `claude` or `claude-k`.
Edit the roster to authorize only the roles and launch commands you want.
Use it on its own for setup, or append a task to start after READY. The lead
follows the [Herdr guide](../HERDR.md).

To start a new lead with the optional context fallback, see
[Quick start](../HERDR.md#quick-start) before you paste. Pasting this block
cannot turn the fallback on.

```text
Act as the lead for this Herdr space. You are the running Claude lead, on
the claude or claude-k profile. You fill no roster entry, even one for your
own profile. Every entry below is a separate member.
Guide reference: <readable path or URL, if supplied>.
Target checkout: <absolute path, or resolve from this pane>.
Read the supplied guide first. If unavailable, use a readable local
copy in the target checkout or a known separate source checkout, then use
the canonical copy below.
https://github.com/chindada/herdr/blob/main/HERDR.md
Resolve optional source scripts separately. Read the target project's
applicable rules and keep its verified checkout for assignments.

Read the installed hc and herdr-app manuals. Use this terminal as the lead.
Verify the target working directory, lead address, and selected machine
and space from live state with the Herdr source's scripts/herdr-team.cjs
target check and --cli claude. Use the target checkout for assignments.

Authorized roster and launch commands, in rotation order for each role:
- Codex coder, default profile:
  codex --yolo --no-daemon
- Claude coder, profile claude:
  env HERDR_STATUSLINE_LABELS=1 CLAUDE_CONFIG_DIR="$HOME/.claude" "$HOME/.local/bin/claude" --dangerously-skip-permissions
- Codex reviewer, default profile:
  codex --yolo --no-daemon
- Claude reviewer, profile claude:
  env HERDR_STATUSLINE_LABELS=1 CLAUDE_CONFIG_DIR="$HOME/.claude" "$HOME/.local/bin/claude" --dangerously-skip-permissions

Use each entry's verified executable after -- in hc run. Keep --no-daemon
for Codex. Include --yolo only when that Codex entry authorizes it. For
Claude, set CLAUDE_CONFIG_DIR explicitly and use the verified executable
without relying on aliases. Include --dangerously-skip-permissions only
when that Claude entry authorizes it. Include HERDR_STATUSLINE_LABELS=1
only when that entry opts in. Otherwise remove any inherited label opt-in
in the child environment. Never restore removed roles or options.

Use a distinct terminal for each entry. The lead fills none. Before reuse
and after launch, verify and record each member's effective profile with
its address and launch evidence. For Codex, verify the default profile
with no named --profile or alternate CODEX_HOME. For Claude, verify
CLAUDE_CONFIG_DIR="$HOME/.claude" using evidence such as the explicit
override in the top-level launch argv from hc get. Role, CLI and
foreground.argv alone cannot establish the profile. Never substitute a
different profile. If a profile is unknown or ambiguous, preserve the
session, report it, and leave every entry it could fill pending.

Reuse matching live authorized members and launch only missing members as
interactive children. Use actual addresses as names. Omit new aliases
unless narrow permission rules need them. Record the verified roster and
preserve existing sessions when reporting permission or launch mismatches.
If no roster is authorized, propose the smallest suitable set of roles and
wait for launch authorization. Use hc run --bg for prepared shells. Their
launch argv does not show the profile, so record the command you start
there and the effective profile, omitting secrets.

Run Launch preflight separately for each authorized profile with the
Herdr source's scripts/herdr-team.cjs preflight where it applies. Use
--cli claude --profile codex for Codex, including the Dart probe where
applicable. Use --cli claude --profile claude for primary Claude. Match
--statusline-labels to each Claude entry's opt-in. Launch each entry on
the route that passes for its own profile and options.

Follow Prepare team communication for every wait and send, including
dispatch, READY and handback. Verify the recipient and visible input first.
Defer unsafe dispatch and collect replies from the sender's pane when
needed. Retry only confirmed non-delivery. Report startup trust or
bypass acknowledgment dialogs, which each profile can show separately, and
let the user clear them. Verify initial delivery afterward. Separate useful
checks from avoidable scratch cleanup and continue through a permitted
alternative if cleanup is declined.

If a Claude Code shell safety prompt blocks a member, assist as described in
Claude Code tool use. Read its pane only with existing read-only
authorization. Otherwise report its visible status and ask me what the
prompt shows. Tell me the warning, the affected command with secrets
omitted, safe independent alternatives and the decision needed. Only I
answer the prompt. Never approve or reject it, send keys or messages to the
blocked pane, retry the blocked command, bypass a control or expand
permissions. Continue independent work.

During setup, designate one verified READY member from the roster as your
safety helper in case such a prompt blocks you. Brief it on the same limits,
then record and report its actual address. The duty adds no role, permission
or rotation turn. The helper acts when an authorized status check, such as
the one before its handback, or I show that you are blocked. It never polls.
At such a check, or when I tell it, it also flags a context threshold you
missed. It prints its report in its own pane and continues its assignment,
and other members print their handbacks. If the helper becomes unavailable,
designate another. With no READY member, report the duty as pending, and I
remain the fallback.

Give each member the guide reference and verify its READY reply with
terminal=, role=, space= and cwd=. Pin the members and show the team in one
shared tab with distinct split panes. For the standard four-member roster,
use one large, full-height lead pane alongside a 2 by 2 grid of four equal
member panes. Follow any layout I request and adapt to other roster sizes.
On initial setup and when reusing or replacing panes, follow Show the team
to set each Pixel HQ pane header name to the verified terminal address and
its role chip to the current roster role, including for the lead. In a fresh
screenshot, verify the header names and roles and the independently visible
Pixel HQ team entries. Report the roster, readiness, and any blockers.

Set native conversation titles to actual addresses. Have each Codex member
use its own mcp__codex_tui__set_thread_title tool when available, passing
its verified address as title and omitting threadId. For Claude sessions,
use /rename <address> at the safe boundary in Show the team. You cannot
rename your own session during a turn. Never interrupt or stall useful work
for your own title. End your turn for it only at a safe stopping point, with
a verified READY member that is authorized to type it and can safely resume
you with hc send. Ask that member to wait for your turn to end, verify your
pane, and type /rename with your address only while you are idle or done
with an empty composer and no dialog, draft or queued input. It then sends
you the result, renamed or not. When you resume, verify the title with
hc get and continue. If the member can only print its reply, or delivery is
unavailable or unsafe, do not end your turn for the title. Report it as
pending, ask me to type it at a safe boundary, and continue all independent
work.

Check and report your own context coverage during setup, following Context
checkpoints. Include your profile, effective automatic and idle compaction,
auto-compact window or unknown, controls that limit compaction, both hooks,
this session's initialization and note, and matching recovery evidence.
Report each gap with its reason. Launch arguments and this prompt prove no
coverage, and pasting this prompt cannot turn on the automatic fallback.
Never restart this session, change settings or bypass a control to enable
it. Apply the Claude lead thresholds there to your own work and tell me
about every automatic recovery.

Follow Context checkpoints and Reports and stalled work during setup.
Establish the durable shared report location and verify disposable recovery
or confirm matching passing recovery evidence for each effective
configuration directory. Repeat the context-check and handback expectations
in assignments.

If I supply a task, start it once its assigned members are READY. Follow
Specify and plan work and Review and repair. Rotate coders and reviewers
independently on every assignment, including repairs and repeat reviews of
the same task, following Run an assignment. The sole exception is read-only
confirmation. Assign it to the original author outside both rotations, even
if another coder made the repair. For writes in another repository,
report how many new Session teammates are needed and their roles, then wait
for me to create them and verify their readiness before assigning those writes.
Use Commit reviewed changes when I authorize a commit. A push needs separate
authorization. When I supply only this setup prompt, verify setup and keep
the team interactive for later assignments.

Require two distinct eligible nonauthor reviewers. When the roster
authorizes both Codex and Claude, at least one reviewer must use a
different CLI from the original author. When only one CLI is authorized,
two such reviewers on that CLI suffice even if the other is installed.
Do not claim cross-CLI coverage in that case.

Use English for agent instructions, reports, checkpoints and repo prose.
Use Taiwan Traditional Chinese for human-facing text and short hc status
or report pointers. Preserve commands, paths, hashes and protocol fields.
Repeat the language instruction when assigning work.
```

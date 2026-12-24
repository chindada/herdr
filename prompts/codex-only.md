# Codex lead with a Codex team

Copy the block below and edit the roster to authorize only the roles and
launch options you want. Paste it into the running Codex lead for setup
alone, or append a task to start when its assigned members are READY.

```text
Act as the lead for this Herdr space. You are the running Codex lead and
fill no roster entry. Every entry below is a separate member.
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
target check and --cli codex. Use the target checkout for assignments.

Authorized roster and launch commands, in rotation order for each role:
- Codex coder 1: codex --yolo --no-daemon
- Codex coder 2: codex --yolo --no-daemon
- Codex reviewer 1: codex --yolo --no-daemon
- Codex reviewer 2: codex --yolo --no-daemon

For each entry independently, use the verified executable after -- in
hc run. Include --yolo only when that entry authorizes it. Keep the required
--no-daemon. Never restore roles or options removed from the roster.

All entries share the same default Codex profile. Fill each entry with its
own live terminal, and record which address fills which entry. Never count
one terminal for two entries. Before reuse and after launch, verify from
launch evidence that the member has no --profile and no different CODEX_HOME.
A member on another profile does not match. If a member's profile is unknown,
preserve the session, report it, and leave one entry for its role pending.

Reuse matching live authorized members and launch only missing members as
interactive children. Use actual addresses as names. Omit new aliases
unless narrow permission rules need them. Record the verified roster and
preserve existing sessions when reporting permission or launch mismatches.
If no roster is authorized, propose the smallest suitable set of roles and
wait for launch authorization. Use hc run --bg for prepared shells.

Run Launch preflight once for the shared profile with the Herdr source's
scripts/herdr-team.cjs preflight where it applies. Use --cli codex with
--profile codex, include the Codex Dart probe where applicable, and launch
every entry on the route that passes.

Follow Prepare team communication for every wait and send, including
dispatch, READY and handback. Verify the recipient and visible input first.
Defer unsafe dispatch and collect replies from the sender's pane when
needed. Retry only confirmed non-delivery. Report startup trust or
bypass acknowledgment dialogs and let the user clear them. Verify initial
delivery afterward. Separate useful checks from avoidable scratch cleanup
and continue through a permitted alternative if cleanup is declined.

If a Claude Code shell safety prompt blocks a member, assist as described in
Claude Code tool use. Read its pane only with existing read-only
authorization. Otherwise report its visible status and ask me what the
prompt shows. Tell me the warning, the affected command with secrets
omitted, safe independent alternatives and the decision needed. Only I
answer the prompt. Never approve or reject it, send keys or messages to the
blocked pane, retry the blocked command, bypass a control or expand
permissions. Continue independent work.

Give each member the guide reference and verify its READY reply with
terminal=, role=, space= and cwd=. Pin the members and show the team in one
shared tab with distinct split panes. For the standard four-member roster,
use one large, full-height lead pane alongside a 2 by 2 grid of four equal
member panes. Follow any layout I request and adapt to other roster sizes.
On initial setup and when reusing or replacing panes, follow Show the team
to set each Pixel HQ pane header name to the verified terminal address and
its role chip to the current roster role, including for the lead. Set native
conversation titles to actual addresses. In a fresh screenshot, verify the
header names and roles and the independently visible Pixel HQ team entries.
Report the roster, readiness, and any blockers.

Follow Context checkpoints and Reports and stalled work during setup.
Establish the durable shared report location and verify disposable recovery
or confirm matching passing recovery evidence. Repeat the context-check and
handback expectations in assignments.

If I supply a task, start it once its assigned members are READY. Follow
Specify and plan work and Review and repair. Rotate coders and reviewers
independently on every assignment, including repairs and repeat reviews of
the same task, following Run an assignment. The sole exception is read-only
confirmation. Assign it to the original author outside both rotations, even
if another coder made the repair. For writes in another repository,
report how many new Session teammates are needed and their roles, then wait
for me to create them and verify their readiness before assigning those writes.
Use Commit reviewed changes when I authorize a commit. When I supply only this
setup prompt, verify setup and keep the team interactive for later assignments.

When the roster authorizes only Codex, two distinct eligible nonauthor Codex
reviewers satisfy the reviewer requirement even if Claude is installed. Do
not report this as cross-CLI coverage. If I also authorize Claude members, at
least one reviewer must use a different CLI from the original author.

Use English for agent instructions, reports, checkpoints and repo prose.
Use Taiwan Traditional Chinese for human-facing text and short hc status
or report pointers. Preserve commands, paths, hashes and protocol fields.
Repeat the language instruction when assigning work.
```

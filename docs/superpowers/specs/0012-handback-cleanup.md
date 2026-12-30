# Clean up finished copies at handback

Successive implementation, verification and review rounds have left full
repository copies and build output on disk. One live team directory reached
223 GB. Release space when each assignment ends while preserving the work
and evidence the team still needs.

## Scope

Change only [HERDR.md](../../../HERDR.md). Keep the checkout, shared review
inputs, digest checks and review gates protected. Apply the same cleanup
rule to both CLIs.

## Handback rules

1. In [Reports and stalled work](../../../HERDR.md#reports-and-stalled-work),
   add cleanup between writing the report and sending or printing the
   handback, so the section reads in that order. Each member deletes only
   repository copies, build output, downloads and scratch they created for
   this assignment and have finished using. Read-only review turns do this
   too, because read-only covers the candidate and the checkout. Keep the
   report, the candidate archive, changes awaiting handoff, anything
   someone else still uses and any copy the very next step needs. For
   evidence, keep only the cited files at the paths in the report and
   remove the rest of the finished repository copy or build output.
   A member who cannot tell whether a copy is in use leaves
   it and says so in the handback.
2. In Reports and stalled work, add this step immediately after rule 1.
   The lead lists each kept copy in the task record and tells its
   creator when the next step finishes or is cancelled, or the
   reason for keeping it otherwise ends. Only the creator removes it, then
   reports the result. This needs no new assignment and moves nobody in
   the rotation. Continued use or a refused deletion still
   protects the copy. If the creator's session has ended, the lead gives
   the user the copy's path and size and leaves the decision to them, and
   no other member may delete it.
3. Run deletion on its own with literal absolute paths. For a read-only
   extraction, first grant write permission only on the directories to
   clean in the member's own finished copy, including one kept for cited
   evidence. Leave file modes unchanged because other copies may share
   hard-linked files. After a denial, leave the remaining paths in place,
   report them and never work around the decision. An open prompt waits
   for the user, and nobody else answers it. Cleanup never holds a gate:
   the finished report stands in for the handback while the lead tells
   the user about the prompt and collects the cleanup result later.
4. Extend the handback message and its example in the same section with
   how much was removed, what was kept and why, including blocked paths.
   The report is finished before cleanup and carries none of this. Keep
   the existing verdict, report path and digest requirements.
5. Remove the advice to leave scratch when cleanup can wait from that
   section's closing paragraph. In
   [Claude Code tool use](../../../HERDR.md#claude-code-tool-use), replace
   the optional cleanup and blanket deferral advice with a link to the
   handback rule. Both sections still separate checks from cleanup and
   forbid bypassing controls. Preserve warning reporting and continued
   permitted work.
6. In [Review and repair](../../../HERDR.md#review-and-repair), follow
   the extraction paragraph with the lead's responsibility. Keep shared
   candidate trees frozen through the gate. Once it passes, or the task is
   cancelled or replaced first, the lead applies these rules to its own
   copies, including the candidate trees it extracted.

## Approaches

Keep one rule in the guide. A cleanup script risks deleting someone
else's data. Duplicating the rule in the four starter prompts invites
drift. Each prompt already directs agents to the guide.

## Acceptance

- A reviewer in a read-only turn finishes the digest checks, writes the
  report, then makes only the directories in their own finished extraction
  writable and removes it before sending. The lead's frozen tree, archive,
  cited evidence and file modes remain unchanged. Only the two cited
  logs remain in the reviewer's build output, both at the reported paths.
- A coder removes 2 GB of finished downloads and keeps a repository copy
  for another member's verification, plus a build that someone may still
  be using. The handback gives the amount, names both and explains why
  they remain. When the verification finishes or is cancelled, the lead
  tells the coder, who removes the repository copy and reports it. The
  verifier never deletes it. Had the coder's session ended, the lead would
  report the copy's path and size for the user to decide.
- A denial blocks the only deletion. The member leaves the path alone and
  reports zero removed, the path and the blocker. If a prompt is open
  while the user is away, the gate proceeds on the finished report and
  the lead collects the cleanup result after the user answers. No retry,
  alternate command or other person's answer bypasses the decision.
- The lead removes its finished extractions after the gate passes, or
  when the task is cancelled or replaced before it. An extraction needed
  for the commit is removed after the commit. The archive, reports, cited
  evidence and any tree still in use remain available.
- Except for a blocked deletion, neither edited section tells a member to
  leave finished copies or put cleanup off. Both still separate checks
  from cleanup and forbid bypassing controls. HERDR.md is the only guide
  file the implementation changes.

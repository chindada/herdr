# Rotate coder and reviewer assignments

Rotate coders and reviewers independently in roster order, even within
one task. Reusing a pair can leave a third reviewer idle. Separate turns
keep reviewer selection from affecting who edits next.

## Scope

Replace the original-author repair default in
[Team operation](../../../HERDR.md#team-operation) and
[Review and repair](../../../HERDR.md#review-and-repair). Limit changes to
the guide and directly affected active instructions. Keep historical
specifications, commands, configuration and runtime behavior unchanged.

## Assignment rules

1. The lead keeps two independent ordered lists in the
   [task record](../../../HERDR.md#run-an-assignment), one for coders and
   one for reviewers. Start each list in roster order. Preserve both lists
   across tasks, phases, handoffs and
   [checkpoints](../../../HERDR.md#context-checkpoints).
2. For each assignment, choose the first authorized, eligible member in
   that role's list. Move only that member to the end when a new working
   turn or acknowledgment confirms the assignment. Count each reviewer
   slot separately. Skipped members keep their places. Clarification,
   handback and retry move nobody.
   Keep the pending member in place through temporary delivery blocks.
   Confirm non-delivery before retrying.
3. Rotate drafting, implementation and repairs, including tiny changes.
   Keep one checkout editor. Record the original author separately for
   each specification, plan and implementation. Only that author performs
   the read-only confirmation, even after another coder repairs the artifact.
   Confirmation advances neither rotation.
4. Fill at least two slots with distinct eligible nonauthors in list
   order. When both CLIs are available, include a reviewer using a
   different CLI from the original author. For the last slot, skip members
   who would leave that requirement unmet. Hold the gate without a valid
   pair. After repair, obtain author confirmation, then rotate reviewers
   for fresh independent read-only reviews of the same new SHA-256.
   Preserve unchanged-digest rules,
   [phase gates](../../../HERDR.md#specify-and-plan-work) and
   [commit requirements](../../../HERDR.md#commit-reviewed-changes).

## Acceptance

Use coders A, B and reviewers R, S, T in that order. A and R use Codex.
B, S and T use Claude Code.

- A drafts a specification. R and S review it. B repairs it. A confirms
  the new digest. T and R review it. The next turns are A and S.
- Resume from a checkpoint after the specification passes. A drafts the
  plan. If an unsent draft blocks S, wait for safe delivery to S.
  A retry after confirmed non-delivery and a clarification cost no extra
  turn. S and T review the plan. A confirms it. Carry B and R into the
  next assignment, even on a new task.
- Separately, B is the author and the reviewer list is S, T, R. Choose S,
  skip T for cross-CLI coverage and choose R. Confirming S, then R leaves
  T, S, R. Resume from a checkpoint with that list. For the next repaired
  digest, choose T, skip S and choose R. Confirming T, then R leaves
  S, T, R, so the following round returns to S and R.
- If R is ineligible and no other Codex reviewer is authorized, hold the
  gate for B's artifact.

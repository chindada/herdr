# Review and fix the Herdr source repository

## Outcome

An operator following the macOS or Ubuntu guides can reach the documented
result or identify the prerequisite that prevents it. The guides, prompts,
templates, helpers and tests agree on who may act, which environment they
use and what each check proves. Review every tracked file, fix each
confirmed in-scope defect and leave a record of the checks and any limits
on the evidence. A clean area needs no edit.

Reviewing only the test results is quick but misses broken instructions and
disagreements between profiles. A live rehearsal exercises integrations but
can change the operator's sessions and settings. Use a full source review
with isolated reproductions. This covers the published instructions and
makes failure cases repeatable while keeping live integration claims limited
to existing, matching evidence.

## Review scope

The baseline is `main` at `a37a29c61ab5be118c214628ad480021c6973260`.
`git ls-tree -r --name-only` at that revision identifies 50 files. Keep
the coverage and findings record at the shared report location outside
the checkout unless the lead specifies another location. Account for every
path, grouping paths that share evidence. Include additions, deletions and
mode changes in the final comparison.

| Baseline paths | Files | What to verify |
| --- | ---: | --- |
| `README.md`, `CHECK.md`, `HERDR.md`, `docs/ubuntu-team-setup.md` | 4 | Trace installation, offline checks, launch and handback. Distinguish source and target checkouts, local and remote machines, desktop and headless operation, and required and optional tools. |
| `AGENTS.md`, `CLAUDE.md`, `.gitignore`, `LICENSE` | 4 | Check rule inheritance, tracking of specifications and exclusion of local plans, and preservation of the license. |
| `codex/`, `claude/`, `grok/` | 10 | Compare each guide with its settings, paths, hooks, MCP configuration and shared status line where applicable. Check default and named Codex profiles, both Claude profiles and Grok's documented limits. |
| `prompts/` | 5 | Follow every starter from the chooser. Verify the authorized roster, setup-only stop, READY, assignment rotation, safe messaging, review and recovery against the team guide. Grok only leads its fixed team. |
| `scripts/` | 5 | Trace the shell checker and both TOML parsers through valid, missing and malformed inputs. Verify target identity, direct and login routes, PTY results and checkpoint isolation by Core, pane, checkout and session. |
| `herdr-app/mods/herdr-team-labels/` | 3 | Check the manifest, overlay and label logic together. Cover check mode, stale mappings, one-time claims, competing writes, partial publication and preservation of unrelated entries. |
| `tests/` | 4 | Compare assertions and fixtures with the behavior promised to operators. Check that failures are observable and fixtures isolate the real Core, app, homes and checkpoints. |
| `docs/superpowers/specs/` (0001 through 0015) | 15 | Trace decisions and superseding requirements. Preserve published history and the [fixed text](0014-grok-lead.md#fixed-interfaces) consumed by the checkpoint tests. |

## Requirements for a fix

A defect is an observable failure of an existing supported use, a materially
wrong or contradictory instruction, or a test that misrepresents such a
contract. Examples include a command that selects the wrong profile, a
broken setup link, a skipped check reported as passed, a credential printed
in diagnostics or a checkpoint restored to the wrong session.

For each finding, record the path and location, affected platform or profile,
expected behavior and its source, actual result, impact and a repeatable
check. A direct comparison of conflicting instructions can establish a
documentation defect. A historical difference, missing optional installation
or unsupported scenario alone does not establish one. Refer ambiguous
requirements and conflicting evidence to the lead for disposition.

Once this specification passes review, complete a read-only review of all
baseline paths. The lead then records a disposition with evidence for every
finding and approves the list of accepted defects. The assigned coder
drafts the plan from that list, naming the paths for each fix and its
regression tests. Implementation may begin only after the plan passes
review and may change only those named paths and this specification.

Send any defect found later to the lead for disposition. If it changes
requirements, the revised specification must pass review first. For each
accepted additional defect, update the plan and pass plan review again
before anyone edits for that defect.

Keep each correction as small as the evidence allows. Reproduce a behavior
failure with a failing regression test before the fix and show it passing
afterward. For prose, show the failing and corrected link, command or
walkthrough. Preserve valid neighboring cases. Follow the project's
[comment requirements](../../../HERDR.md#specify-and-plan-work) for changed
code. Never weaken an assertion to make a failure disappear.

## Constraints and exclusions

- Preserve existing role and approval boundaries, launch options and
  opt-ins. Check that offline results, connection checks and authenticated
  access remain distinct. Use synthetic credentials and report only names
  and status. Keep real user configuration and checkpoint data private.
- Use scratch homes, stub commands and the fake mod API for reproductions.
  Do not install or update tools, change live profiles, launch agents, send
  test input to live panes, compact sessions, change layouts or labels, or
  restart the Core or app. Never run `herdr-app check` on the source mod because it
  writes generated files. Use a disposable copy for an affected mod.
- Exclude new features, new platform or roster support, speculative
  refactoring, cosmetic rewrites, license changes, changes to other
  repositories, commits and pushes. Preserve unrelated work.
- This specification authorizes no implementation. Apply the separate
  [specification, plan and implementation gates](../../../HERDR.md#review-and-repair).
  Only the assigned editor writes in the checkout. Reviews and original
  author confirmations are read-only.

## Required checks and acceptance

1. The coverage and findings record reconciles with the baseline and final
   file lists. Each area has a result and supporting evidence. Each change
   outside this specification traces to a fix or regression test named in
   the reviewed plan for an accepted defect. Explain every rejected or
   unresolved finding.
2. Record baseline and final results from the repository root in an
   isolated copy with Python 3.11 or later, Node.js, Git, `jq` and the
   shell tools used by the fixtures. Run both suites and any new tests.

   ```sh
   python3 -B -m unittest discover -s tests -p 'test_*.py' -v
   node --test tests/test_herdr_team_labels.mjs
   ```

   Verify discovery of `test_check_env.py`, `test_herdr_context.py` and
   `test_herdr_team.py` and execution of the label tests. The baseline
   source declares 42 Python test methods and 14 Node tests. Account for
   count changes, skips and import errors. Both final commands must pass
   with no lost coverage or unexplained skips.
3. Parse the shipped JSON and TOML files. Check both shell scripts with
   `/bin/sh -n` individually, including `scripts/check-env.zsh` despite its
   suffix. Check Python syntax without writing bytecode and run
   `node --check` on each Node helper. Check changed shell examples with
   their documented shell. Verify local links and anchors, template paths,
   executable modes and the five starter choices. For changed mod code,
   also require a passing isolated `herdr-app check`.
4. Trace a supported success and a relevant failure for each affected
   workflow. Verify the offline checker's exit codes for success (0),
   required failures (1) and usage errors (2). Trace the print-only reply
   rule when a recipient has a draft or queued input. Verify that a
   mismatched owner cannot restore a note. Distinguish source inspection,
   fixture results and observed runtime behavior. Record the
   platform, versions, commands, exits and gaps. Keep untested Ubuntu,
   remote, live hook and provider behavior explicitly unverified.
5. In the final coverage and findings record, list each changed file that
   operators install, its installed location, the documented reinstall or
   merge step and any requirement to start a fresh session. Leave these
   actions to the user. If no installed file changes, say so explicitly.
6. Check the full delta for whitespace errors with `git diff --check HEAD` and
   an equivalent check for new untracked files. Confirm paths and modes
   against the authorized scope. A required check that cannot run remains
   blocked. Acceptance requires passing checks, no open actionable
   in-scope findings, original author confirmation and two eligible
   independent clean reviews of the same final archive SHA-256.

## Evidence for the checks

- Context7 returned CPython 3.14.10. The installed Python 3.14.11 help and
  [3.14 discovery reference](https://docs.python.org/3.14/library/unittest.html#test-discovery)
  agree on the start directory and pattern. The explicit directory selects
  this repository's test modules.
- Context7 returned the Node.js main branch. Installed Node.js 26.13.1
  exposes `--test`. Its [versioned test runner manual](https://nodejs.org/download/release/v26.13.1/docs/api/test.html#running-tests-from-the-command-line)
  omits `tests/test_*.mjs` from default discovery, so name the file explicitly.
- Context7 pointed to Anthropic's [PreCompact](https://code.claude.com/docs/en/hooks#precompact)
  reference. Its [hook failure rules](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails)
  set a minimum of 2.1.295 for command hook `onFailure`. Installed Claude
  Code 2.1.358 meets it. Check both deliberate blocking and helper failure
  against the [template](../../../claude/settings.json).
- Use the installed `hc --skill` (0.1.23) and `herdr-app --skill` (0.1.21)
  manuals and command help for local Herdr behavior. The [checkpoint guide](../../../HERDR.md#verify-checkpoint-recovery)
  cites a Codex 0.172.0 test. Installed Codex is 0.180.0. Grok Build 2.0.31
  matches the version in [0014](0014-grok-lead.md). Neither version
  comparison establishes live hook trust or successful recovery.

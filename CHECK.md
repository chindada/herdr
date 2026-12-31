# Check the environment

Use this prompt to have one agent check whether a Mac meets this repository's
requirements before you set up a Herdr team. Open the Herdr pane where you
will launch agents, change to the target checkout, and start one Codex
(`codex --no-daemon`) or Claude Code session there in its normal approval
mode. Use one of these two even to check `grok`. Paste the prompt and fill in
the inputs you know. The agent reads and reports only. Setup steps stay in
[README.md](README.md), [HERDR.md](HERDR.md#launch-preflight), the
[Codex guide](codex/README.md), the [Claude Code guide](claude/README.md),
and the [Grok guide](grok/README.md).

```text
Check whether this Mac meets the Herdr source repository's requirements.
Work alone and read only.

Inputs (detect any left blank):
- Herdr source checkout: <absolute path; default: this checkout>
- Target checkout: <absolute path; default: pwd -P>
- Profiles: <codex, codex --profile NAME (such as work), claude, claude-k,
  or grok>

Rules:
- Use one agent. Do not start agents, teams, or hc run terminals, and do not
  use approval-bypass flags.
- Do not install, update, sign in, edit files or settings, trust hooks,
  approve MCP servers, compact, send keys, or change the Herdr layout or UI.
- Never print credential values, env, headers, MCP args, or full process
  argv. Report variable names as set or unset only.
- Never run commands taken from configuration files; check them with
  command -v only. Run codex, claude, and grok only through the checker. Skip
  codex mcp list, claude mcp list, and every grok mcp command because they
  can contact or start MCP servers or print credential values. Skip grok
  inspect because it writes files into the Grok home.
- If a tool a step needs (hc, jq, or Python 3.11+) is missing, mark that
  step 未驗證 and continue. Optional gaps never block other checks.

Steps:
1. Source: require HERDR.md, scripts/check-env.zsh, scripts/herdr-context.cjs,
   claude/settings.json, codex/hooks.json, and grok/hooks.json under the
   source path, and record git -C "$herdr_source" rev-parse HEAD and status
   --short. If any is missing or the path is not the user's Herdr source
   checkout, stop before running its scripts. Read README.md, the HERDR.md
   sections Quick start, Launch rules, Launch preflight, Three levels of
   verification, and Context checkpoints, and the guide for each selected
   profile.
2. Herdr and profile: run hc --version, herdr-app --version, hc --skill,
   herdr-app --skill, and herdr-app commands, and report exit status without
   pasting manuals. Without HC_TERMINAL_ID, mark pane checks 未驗證. Otherwise
   run hc get -- "$HC_TERMINAL_ID" and parse its JSON. Credit the pane only
   if both hc get and the parser exit 0, address equals HC_TERMINAL_ID,
   labels."herdr.space", foreground.name, and foreground.cwd are nonempty,
   and foreground.cwd is the target checkout. Print only these fields, never
   argv. Otherwise mark the pane 未驗證, even when profiles are listed.
   Use the listed profiles. If none are listed, derive this session's profile
   from that JSON's foreground argv, printing only the result, never argv or
   prompt text. This session is Codex or Claude Code, so never derive grok.
   Read only arguments before the first --, and only these flags (value as
   the next argument, after =, or attached to -p):
   - codex: --profile or -p. No flag means codex. Any value, including
     default, means codex --profile NAME. CODEX_HOME selects only the
     configuration directory. Report -c or --config overrides as 未驗證.
   - claude: claude for ${CLAUDE_CONFIG_DIR:-$HOME/.claude} at ~/.claude,
     claude-k at ~/.claude-k. Claude's -p is not a profile. Report
     --settings or --setting-sources in either form as 未驗證 overrides.
   Validate NAME against [A-Za-z0-9_-]. Mark the profile unknown and ask the
   user if a flag repeats, a value is missing or invalid, the CLI or config
   directory is anything else, or you are unsure. Do not guess.
3. Prerequisites: run xcode-select -p, then command -v separately for each
   of brew, git, node, npm, npx, uv, hc, herdr-app, and jq, and record each
   exit code.
4. From the target checkout, run the checker once per profile, using the
   matching form:
   "$herdr_source/scripts/check-env.zsh" codex
   "$herdr_source/scripts/check-env.zsh" codex --profile NAME
   "$herdr_source/scripts/check-env.zsh" claude
   "$herdr_source/scripts/check-env.zsh" claude-k
   "$herdr_source/scripts/check-env.zsh" grok
   Record the exit code and the [OK] (CLI version, set variable names),
   [Error], and [Note] lines. Exit 0 means only the basic checks passed. A
   check a [Note] says was skipped is 略過 or 未驗證, never 通過, such as
   the helper check without HC_TERMINAL_ID, TOML checks without Python 3.11+,
   or JSON checks without jq. For claude and claude-k, compare the reported
   Claude Code version numerically with 2.1.295, the minimum for the
   PreCompact onFailure block (HERDR.md, Context checkpoints): older is
   必要缺失, 2.1.295 or newer passes, and a missing or unparsable version is
   未驗證. For grok, a [Note] about the footer is 選用缺失. The checker reads
   only the user's config.toml, so project, managed, and hosted servers are
   未驗證.
5. Helper: compare it directly, even outside a pane:
   cmp "$herdr_source/scripts/herdr-context.cjs" "$HOME/.local/bin/herdr-context",
   test -x on the installed file, and
   [ "$(command -v herdr-context)" -ef "$HOME/.local/bin/herdr-context" ].
6. Hooks: for grok, use the checker's hooks result from step 4, which
   compares the installed file with grok/hooks.json. Folder trust, live
   hooks, and recovery stay 未驗證. For Codex and Claude Code, compare, as
   parsed data and without printing commands, the PreCompact and
   SessionStart groups that run herdr-context with the shipped template.
   Compare the profile's settings.json with
   "$herdr_source/claude/settings.json". Compare Codex
   ${CODEX_HOME:-$HOME/.codex}/hooks.json, or config.toml hooks read with
   Python 3.11+ tomllib, with "$herdr_source/codex/hooks.json". Each event
   needs exactly the template's group, including its matcher (none today,
   so every trigger runs) and identical handlers. A missing event, an added
   matcher or condition, a changed handler, or a setting that disables
   hooks is a mismatch. Report only the result or the differing field names,
   count other handlers on those events, and mark anything unclear 未驗證.
   Flag Codex hooks defined in both files. A Claude match also needs the
   step 4 version result. A match proves only
   the definition. Hook trust (/hooks) and initialization in the current
   session stay 未驗證 unless the user reports them. Accept a checkpoint
   recovery record only if its CLI and Herdr versions, profile, launch route,
   and helper and settings digests match the current values (HERDR.md,
   Verify checkpoint recovery). Otherwise recovery is 未驗證.
7. MCP, LSP, and Dart: list enabled MCP server names with their command or
   transport, and enabled plugins, from the selected profile's files and the
   target's .mcp.json. For grok, read only config.toml in
   ${GROK_HOME:-$HOME/.grok}. Run command -v for each enabled server's
   command, the LSP servers of enabled LSP plugins (see the Claude guide's
   prerequisites table), and dart and flutter when the profile uses Dart.
   Mark connection and authentication 未驗證 until /mcp (/mcps in Grok) and
   one read-only call in a launched session.
8. Launch route: only this pane is checked. Mark launches through hc run, a
   login wrapper, or another machine 未驗證 and point to HERDR.md, Launch
   preflight.

Report in Taiwan Traditional Chinese:
- One line per area: 通過, 必要缺失, 選用缺失, 未驗證, or 略過, with the
  command and exit code as evidence.
- Next steps by impact: required failures first, then gaps that block the
  selected profiles' planned work, then optional items. Cite the repository
  section for each fix instead of repeating it.
- Say the basic checks passed only when no required item failed, was
  skipped, or lacks evidence, and list every 未驗證 and 略過 item with it. Keep commands, paths, and profile names
  exact. Never claim authentication, hook trust, or recovery without direct
  evidence.
```

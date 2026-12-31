# Playwright command and skill for Claude Code and Codex

On a new computer or profile, a reader can install or update
[`playwright-cli`][cli] and its skill for either tool without changing
the project. Browser work can rotate between Claude Code and Codex.

## Scope and approaches

**A. Claude Code only** keeps the instructions in one guide but leaves
Codex members without setup steps. **B. Both guides** is the approved
approach. Keep the shared instructions in the Claude guide and link to
them from Codex. Only those two guides change in the implementation.

## Claude Code

End [6. Optional plugins](../../../claude/README.md#6-optional-plugins)
with `### Playwright command and skill`. Distinguish the skill, which
teaches the shell command, from the [Playwright MCP plugin][mcp]. Both
can be installed. Keep both profiles' plugin install lists intact.

Use the same commands for installation and updates. Name the target
because defaults vary by version. Without `--global` the [installer][install]
changes the current project. Reinstall each skill after every CLI update.
The [version check][check] looks in the working directory and can miss
outdated home copies.

```sh
npm install -g @playwright/cli@latest
playwright-cli install --skills=claude --global
```

With `--skills=claude --global`, the [installer][skills] writes to
`~/.claude/skills` regardless of `CLAUDE_CONFIG_DIR`. For `claude-k`, repeat
this copy after each install or update. Both steps can leave files that
newer versions no longer ship.

```sh
mkdir -p "$HOME/.claude-k/skills/playwright-cli" &&
  cp -R "$HOME/.claude/skills/playwright-cli/." "$HOME/.claude-k/skills/playwright-cli/"
```

By default, `playwright-cli open` uses the installed [Google Chrome][browser].
Recommend `playwright-cli open --browser=chromium` for Playwright's own build.
Only if that build is missing, run `playwright-cli install-browser chromium`.
Prefix it with `PLAYWRIGHT_SKIP_BROWSER_GC=1` to [keep other builds][gc].
The [default output][output] goes into `.playwright-cli/` where the browser
was opened. Its own `.gitignore` keeps the output out of Git.

## Codex

In [Optional skills and plugins](../../../codex/README.md#optional-skills-and-plugins),
link to `../claude/README.md#playwright-command-and-skill` for the npm
step, browser choice and output. After installing or updating the CLI,
use this command once for the [shared user directory][codex]
`$HOME/.agents/skills` across the default, `work` and `review` profiles.

```sh
playwright-cli install --skills=agents --global
```

## Limits and acceptance

- Keep setup optional. Omit machine details, version inventories, token
  savings, deletion commands and advice to edit the project's `.gitignore`.
- From either guide, trace a fresh install and an update. A Codex-only
  reader can skip both Claude steps. A `claude-k` user can refresh an
  existing copy without nesting another `playwright-cli` directory.
- Write the two sections in parallel. After merging, check both guides
  together once. The Codex link reaches the exact new heading, all new
  commands pass `zsh -n`, whitespace is clean and only the two guides
  differ. Run no installs or browser sessions.

[cli]: https://github.com/microsoft/playwright-cli
[mcp]: https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/external_plugins/playwright/.mcp.json
[install]: https://raw.githubusercontent.com/microsoft/playwright/main/packages/playwright-core/src/tools/cli-daemon/program.ts
[check]: https://raw.githubusercontent.com/microsoft/playwright-cli/main/skillCheck.js
[skills]: https://raw.githubusercontent.com/microsoft/playwright/main/packages/playwright-core/src/tools/utils/installSkills.ts
[browser]: https://raw.githubusercontent.com/microsoft/playwright/main/packages/playwright-core/src/tools/mcp/config.ts
[gc]: https://playwright.dev/docs/browsers#stale-browser-removal
[output]: https://raw.githubusercontent.com/microsoft/playwright/main/packages/playwright-core/src/tools/backend/context.ts
[codex]: https://learn.chatgpt.com/docs/build-skills

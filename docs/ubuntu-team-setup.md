# Set up a Herdr team on Ubuntu

Use this guide to prepare an Ubuntu host, verify the launch route, and bring
the requested Codex and Claude Code members to READY. The lead coordinates
roles and review in the [Herdr team guide](../HERDR.md). The host owner
manages system packages, service accounts, and display policy. Each account
owner supplies and rotates their own credentials.

## Ubuntu prerequisites

Work from the verified target checkout on the machine that will run the
member. On an Ubuntu host where you administer packages, install the
missing prerequisites from APT. [Ubuntu package management][ubuntu-apt].

```sh
sudo apt update
sudo apt install git ca-certificates curl python3
```

Use `xz-utils` for XZ SDK or release archives, `jq` where the Claude
profile's checks or status line need it, and Zsh if you select that launch
route. `scripts/check-env.zsh` runs via `/bin/sh`. Its Codex TOML check
needs Python 3.11 or newer, and the checkpoint helper needs Node. Install
or reuse [Node.js with npm and npx][node], [uv][uv], and [Herdr Core][core].
Add their verified binary directories to the launch route's PATH. Use an
existing managed installation or a user-owned directory where available.

Install the [Herdr desktop app][app] on the machine operating the layout.
The Linux app needs a graphical session and a working Vulkan driver. A
headless Core can run the terminal workflow, with layout verification
handled from an authorized desktop session when requested.

Use [Set up Codex](../codex/README.md) or
[Set up Claude Code](../claude/README.md) for installation, sign-in, and the
selected profiles and MCP registrations. Install profile-specific tools
only when needed. Use the [official Go release][go] for `gopls` and the
[GitHub MCP Server release][github-mcp] for the target architecture where
the profile uses it. A lead who is authorized to commit can install
[CodeGPT][codegpt] for the [team commit procedure](../HERDR.md#commit-reviewed-changes).
Verify publisher checksums for downloaded archives before extracting or
running them. The iOS Simulator MCP uses Xcode and belongs on a supported
[macOS host][xcode].

## Launch and verify the team

### Check the bare Core and the selected login route

Follow [Launch preflight](../HERDR.md#launch-preflight). Record the Core,
machine, checkout, absolute CLI path, wrapper, profile, settings,
nonsecret overrides, and authorized arguments. Use the installed `hc --skill`
and `hc <command> --help` for arguments.

Start with an actual bare Core check. This example probes Dart for a
profile that needs it. Bind `project_dir` to the absolute target checkout
and `herdr_source` to the verified Herdr source checkout on that machine.
Use Bash for the arrays below. Leave `route` empty for the local Core
or use `route=(--on "$machine")` for a verified remote machine.

```bash
route=()
hc exec "${route[@]}" --cwd "$project_dir" -- /bin/sh -c 'command -v dart'
```

Run the existing environment check on the route you intend to use. A
passing direct route can be used as it is. If it lacks tools or exported
variables, test a login wrapper or an explicit nonsecret child PATH. The
Bash wrapper below reads login startup files, which may source the user's
interactive setup. The first argument after the command string is the
`$0` sentinel. All remaining arguments are forwarded as separate words.
Verify the result on the selected Core. Share nonsecret PATH setup across
Bash and Zsh where appropriate, and verify each login route you use.
[Bash invocation][bash-cli] and [Bash startup files][bash-startup].

```bash
hc exec "${route[@]}" --cwd "$project_dir" -- \
  /bin/bash -lic 'exec "$@"' herdr-member \
  "$herdr_source/scripts/check-env.zsh" codex --profile work

hc exec "${route[@]}" --cwd "$project_dir" -- \
  /bin/bash -lic 'exec "$@"' herdr-member \
  env "CLAUDE_CONFIG_DIR=$claude_config_dir" \
  "$herdr_source/scripts/check-env.zsh" claude
```

The Codex example uses the named `work` profile. Omit the profile argument
for the default profile. Choose `claude` or `claude-k` for the Claude
configuration in use. The helper checks the standard profile directories
for those names. For a custom directory, verify the effective configuration
and subprocesses separately. Use the same selected environment, including
role settings and any telemetry opt-in, for your pane verification.
Confirm `command -v` for required MCP and language server executables,
including Dart when enabled.

Repeat the check in a non-agent PTY on the same machine with the same
wrapper, cwd, profile and overrides, or check the environment in the
actual intended pane before launching. This is the PTY counterpart to the
Codex example. Use the corresponding Claude preflight argv shown above
for Claude. Check the returned terminal and completion result with
`hc wait`, `hc get` and `hc read`.

```bash
hc run --bg "${route[@]}" --cwd "$project_dir" -- \
  /bin/bash -lic 'exec "$@"' herdr-member \
  "$herdr_source/scripts/check-env.zsh" codex --profile work
```

If a required credential is absent, report the affected capability as
blocked and use the [prepared-shell flow](../HERDR.md#launch-preflight).
Reuse an authorized managed credential source where the verified child
actually inherits it. Otherwise the user enters it in the prepared
interactive shell. This example uses Bash and a GitLab token. Continue
after a successful read and a child reports `set`. Keep tracing off and
keep values in the environment. Report variable names and presence only.

```bash
set +x +v
if IFS= read -r -s -p 'GitLab token: ' GITLAB_PERSONAL_ACCESS_TOKEN; then
  printf '\n'
  export GITLAB_PERSONAL_ACCESS_TOKEN
  /bin/sh -c '
    if [ -n "${GITLAB_PERSONAL_ACCESS_TOKEN:-}" ]; then
      printf "%s set\n" GITLAB_PERSONAL_ACCESS_TOKEN
    else
      printf "%s unset\n" GITLAB_PERSONAL_ACCESS_TOKEN
    fi
  '
fi
```

Verify the selected paths, profile and options in that same shell and
launch the approved argv there with `exec`. A new `hc exec` sees the Core
environment. Keep literal variable references in MCP registrations.
[Claude MCP environment expansion][claude-mcp].

### Launch on the verified route

[Add a member](../HERDR.md#add-a-member) defines launch authority and how
to handle startup prompts. Set `lead`, `space_id`, `onboarding_prompt`,
`codex_bin` and `claude_bin` from the verified roster and target machine.
For Claude, use the selected `claude_config_dir` and `role_settings`.
Edit the argument arrays before running the examples. An empty
`codex_permission` uses the verified effective policy of the selected
Codex profile. Add `--yolo` only for the explicitly authorized Codex mode.
Claude starts in Manual mode with `--permission-mode default`. For
authorized Auto mode, replace the entire array with
`claude_mode=(--permission-mode auto)` when the account and managed policy
support it. Keep the selected role settings and forwarded arguments.
For opted-in Claude telemetry, append `HERDR_STATUSLINE_LABELS=1` to
`claude_environment`. A root or sudo Claude launch can reject
`--dangerously-skip-permissions`. Use an authorized non-root account
or a manual approval route in that case.
[Claude Code permissions][claude-permissions] and
[starting permission modes][claude-mode].

```bash
codex_permission=()
hc run --bg "${route[@]}" --cwd "$project_dir" --parent "$lead" \
  --label "herdr.space=$space_id" -- \
  /bin/bash -lic 'exec "$@"' herdr-member \
  "$codex_bin" --no-daemon --profile work "${codex_permission[@]}" \
  -- "$onboarding_prompt"

claude_mode=(--permission-mode default)
claude_environment=("CLAUDE_CONFIG_DIR=$claude_config_dir")
hc run --bg "${route[@]}" --cwd "$project_dir" --parent "$lead" \
  --label "herdr.space=$space_id" -- \
  /bin/bash -lic 'exec "$@"' herdr-member \
  env "${claude_environment[@]}" "$claude_bin" "${claude_mode[@]}" \
  --settings "$role_settings" -- "$onboarding_prompt"
```

Use the verified full address returned by `hc run` on a remote Core. Check
`hc get -- "$member"` for live address, parent, space, `foreground.argv`
and `foreground.cwd`. Bind the resulting pane to its roster role and wait
for its [READY handback](../HERDR.md#onboard-a-member). Leave startup
dialogs for the user. Verify that both Claude coder and reviewer settings
deny `codegpt commit`, `git commit`, and `git push`. Verify the reviewer's
write restrictions and read-only remote access, using the chosen
[Claude role settings](../claude/README.md#roles-and-preferences) or
[Codex review profile](../codex/README.md#review-profile). The lead assigns
a single editor per edit turn.

### Verify checkpoints and provider access

Install `herdr-context` and follow [Context checkpoints](../HERDR.md#context-checkpoints).
On first use, the operator verifies and trusts both Codex hooks in
`/hooks`. If `SessionStart` was untrusted when the session started, start
fresh after trust and record its task. Before relying on compaction, use
matching disposable recovery evidence or have the lead verify that the
same-route hooks save and restore the checkpoint. Codex leads and all
members follow the guide for the 60% note refresh and 80% safe stop and
compaction. A Claude lead follows the
[lead context thresholds](../HERDR.md#lead-context-thresholds) instead. It
asks a peer to compact at 70% and suspends new dispatch at 80%.

Use the [three verification levels](../HERDR.md#three-levels-of-verification)
to record environment preflight, live tool discovery, and read-only tool
results separately. A keyless Context7 call is public. For a capability
that needs authentication, use a representative authenticated read through
the actual CLI and verify the role's permissions. Following an authorized
credential rotation, verify a child on the chosen route, relaunch or
resume the affected CLI as a fresh process, then run the live check again.
Record missing optional access, including pending OAuth, against the
affected work. Follow the [team report procedure](../HERDR.md#reports-and-stalled-work).

## Optional capabilities

### Flutter and Dart

Select the official Linux archive for the target architecture, and check
its publisher SHA-256. Create a fresh SDK location accessible by the
intended SDK user. Prefer extracting as that account. Use variables
`flutter_sha256`, `flutter_archive` and `sdk_parent` bound to the verified
publisher checksum, local archive, and fresh parent directory.

```sh
printf '%s  %s\n' "$flutter_sha256" "$flutter_archive" | sha256sum -c - &&
  tar --no-same-owner -xf "$flutter_archive" -C "$sdk_parent"
```

With GNU tar, `--no-same-owner` gives the extracted files to the extracting
user. If root extracts for another account, set `sdk_user` to the intended
account and `sdk_dir` to `"$sdk_parent/flutter"`. Verify that this path
identifies the new extracted tree under the fresh parent. Hand ownership
of that tree to the intended account with GNU
`chown -hR -P -- "$sdk_user" "$sdk_dir"` and check that account can traverse
the parent directories. Apply the ownership
correction only to that fresh tree. Git exit 128 for
dubious SDK ownership calls for checking the handoff. Keep Git's ownership
protection enabled.
[Flutter manual installation][flutter] and [GNU tar ownership options][tar].

Run these commands as the intended SDK user on that account's actual
launch route. Check that both tools resolve from the selected SDK before
accepting the revision and versions.

```sh
command -v flutter &&
  command -v dart &&
  git -C "$sdk_dir" rev-parse HEAD &&
  flutter --version &&
  dart --version
```

### TypeScript LSP in a separate prefix

Use an operator-owned tooling prefix to preserve the project's existing
compiler. The verified pair is TypeScript Language Server 6.1.0 and
TypeScript 6.0.3. Bind `lsp_prefix` to the separate directory.

```sh
mkdir -p "$lsp_prefix" &&
  npm install --prefix "$lsp_prefix" --save-exact \
    typescript-language-server@6.1.0 typescript@6.0.3
```

Save this as an executable named `typescript-language-server` in a
directory on the selected Claude route's PATH. Replace the placeholders
when saving the script with the verified absolute Node executable and
the absolute `lib/cli.mjs` entrypoint in the separate prefix. Quote each
full path as its own shell word. The example uses single quotes. If a path
contains an apostrophe, represent it inside the quoted word as `'\''`.
Keep the prefix's full `.bin` directory off the project PATH.

```sh
#!/bin/sh
exec '/absolute/path/to/node' \
  '/absolute/path/to/lsp-prefix/node_modules/typescript-language-server/lib/cli.mjs' \
  "$@"
```

Use `command -v typescript-language-server` on the actual route and verify
`command -v tsc` and `tsc --version` before and after. Run the selected
`typescript-language-server --stdio` with an LSP client. Send `initialize`,
`initialized`, `textDocument/didOpen` and `textDocument/documentSymbol` for
a scratch TypeScript file with a named declaration. Verify the returned
symbol, version and source from `$/typescriptVersion`, and the actual
`tsserver.js` path from its child process. Check both a workspace without
TypeScript and a scratch workspace with a valid competing installation.
The tested server selects the bundled prefix in the first case and the
workspace tsserver in the second, even at the same version.

Check the same evidence for the active Claude plugin on the actual
workspace. If it selects another tsserver, record the observed source and
path. A client with a supported explicit selection option can choose the
intended tsserver and repeat the checks. In direct stdio testing,
`initializationOptions.tsserver.path` selects the prefix copy. For a
client without a supported override, describe the bundled fallback and
mark the pinned-pair result blocked if a different tsserver is selected.
Keep the project's compiler in place.
[Language Server v6.1.0][typescript-lsp] and
[versioned selection configuration][ts-config].

### Playwright MCP

Use one applicable MCP registration with a non-root browser user,
credential-free child environment, headless Chromium, isolated browser
state, and the sandbox enabled. On a root host, the operator can provide
a dedicated non-root account with access limited to its private browser
state. For the tested Playwright MCP 0.0.86, check `--headless`,
`--isolated` and `--sandbox` against the installed help. Through the
actual registration, list tabs with `browser_tabs` in a fresh test
session. While the browser is still running, verify its effective user
with `ps -o euid= -p "$browser_pid"` and check Chromium's local
`chrome://sandbox` diagnostics or a supported equivalent. Require a
positive result, such as Chromium reporting that it is adequately
sandboxed, before reporting sandboxed readiness. Close the test session
with `browser_close` after those observations. For
example, successful tab calls with a non-root EUID and no sandbox
observation establish that the browser responded. Record sandboxed
readiness as unverified in that case. Record stored registration and
flag checks separately from the observed runtime sandbox state.
Unavailable host sandbox support remains a blocker for browser work.
[Playwright MCP v0.0.86][playwright-mcp] and
[Playwright Chromium sandbox guidance][playwright-sandbox].

### ESXi guest console

Check three layers independently. Herdr can render through its virtual
display. For the Ubuntu guest's graphical seat, use `loginctl list-sessions`
to identify the active session or greeter and read the VMware virtual
connector's status and DPMS state in `/sys/class/drm` where exposed.
Then confirm what the actual ESXi or VMRC client renders. Guest scanout
status and client visibility have separate checks. Persistent GDM and
hypervisor changes belong to the host owner.
[Mutter 50.1 display interface][mutter].

[ubuntu-apt]: https://ubuntu.com/server/docs/how-to/software/package-management/
[node]: https://nodejs.org/en/download
[uv]: https://docs.astral.sh/uv/getting-started/installation/
[core]: https://github.com/herdrdev/herdr-core#install
[app]: https://github.com/herdrdev/herdr-app#install
[go]: https://go.dev/dl/
[github-mcp]: https://github.com/github/github-mcp-server/releases
[codegpt]: https://github.com/appleboy/CodeGPT
[xcode]: https://developer.apple.com/xcode/system-requirements/
[bash-cli]: https://www.gnu.org/software/bash/manual/html_node/Invoking-Bash.html
[bash-startup]: https://www.gnu.org/software/bash/manual/html_node/Bash-Startup-Files.html
[claude-mcp]: https://code.claude.com/docs/en/mcp
[claude-permissions]: https://code.claude.com/docs/en/permissions
[claude-mode]: https://code.claude.com/docs/en/permission-modes#which-mode-a-session-starts-in
[flutter]: https://docs.flutter.dev/install/manual
[tar]: https://www.gnu.org/software/tar/manual/html_node/Attributes.html
[typescript-lsp]: https://github.com/typescript-language-server/typescript-language-server/blob/v6.1.0/README.md
[ts-config]: https://github.com/typescript-language-server/typescript-language-server/blob/v6.1.0/docs/configuration.md
[playwright-mcp]: https://github.com/microsoft/playwright-mcp/blob/v0.0.86/README.md
[playwright-sandbox]: https://playwright.dev/docs/docker
[mutter]: https://raw.githubusercontent.com/GNOME/mutter/50.1/data/dbus-interfaces/org.gnome.Mutter.DisplayConfig.xml

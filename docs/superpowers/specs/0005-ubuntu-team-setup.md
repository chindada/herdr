# Ubuntu setup for Herdr teams

Add a focused Ubuntu setup guide for operators launching or joining a Codex
and Claude Code team. An operator should be able to reach READY on the
authorized launch route and verify the capabilities required by the roster.
Keep workspace policy and provider access under the existing host, account,
and team owners.

## Evidence and provenance

The original operator's verified handback documents initial provisioning on
an Ubuntu 26.04.1 LTS x86-64 guest on 2026-12-05. It records Ubuntu APT,
native CLI, and official archive and package sources. An existing Bash
terminal and a fresh login Zsh PTY resolved the provisioned executables
through shared user environment setup. CLI account sign-in was verified.
Scoped MCP credential variables were unset where required, and
authenticated MCP calls were pending.

A separate local artifact inspection confirmed the presence and contents
of provisioning scripts and later profile changes. The script execution
history and authorship are unknown from that inspection. The lead's health
and remediation records establish the later checks and changes.

- The bare Core route missed executables found on the working Bash login
  route. In the later environment, Bash received scoped credentials and
  login Zsh did not. The same Core and checkout were tested in preflight
  and interactive panes. That credential difference belongs to the tested
  startup configuration.
- The official Flutter archive passed its SHA-256 check. Root extraction
  kept its numeric ownership and Flutter's Git ownership check exited
  128. The operator corrected ownership within the new SDK tree and
  successfully rechecked Flutter and Dart.
- Codex 0.173.0 served public Context7 and Dart MCP calls. Claude Code
  2.1.337 on the repaired route passed authenticated reads. After a GitLab
  credential change, the old processes still held the previous credential.
  Resuming the conversations in fresh processes restored authenticated
  reads, and the reviewer verified read-only mode and its restricted tool
  surface.
- A TypeScript language server 6.1.0 setup failed when it selected an
  installation that lacked `tsserver`. A separate TypeScript 6.0.3
  `tsserver` paired with that language server passed a direct LSP check and
  an actual Claude `documentSymbol` request. The project compiler still
  reported 7.0.2.
- Playwright MCP 0.0.86 was registered before Chromium failed its first
  browser call as root. A single registration using an isolated non-root
  headless browser with the sandbox enabled passed direct MCP and live
  Claude smoke tests.
- Disposable sessions verified checkpoint save and load. The corrected
  Claude Bash and reviewer route passed recovery with the same recorded
  task data. The lead verified roster bindings and the requested desktop
  view separately from runtime and authentication checks.

These versions record the tested environment. Use supported compatible
versions and verify the selected combination on the target host.

## Options and deliverables

| Approach | Tradeoff |
| --- | --- |
| Add an Ubuntu guide and link it from the root README | Gives Ubuntu users a platform entry point and a runnable route while keeping team and CLI procedures in their existing guides. Select this option. |
| Expand the root README, HERDR guide, and CLI guides inline | Surfaces Linux details near each topic but distributes the Ubuntu sequence across several guides and duplicates launch and role examples. |
| Add an installer or automation | Can reduce setup steps on a host with a fixed provisioning policy. Tool installation, credential delivery, account selection, and graphical ownership differ between hosts. The existing preflight and verification tools cover the demonstrated gaps. |

Proposed implementation files after specification and plan review:

- `README.md` adds an Ubuntu setup link alongside the macOS workflow and
  identifies the existing Homebrew and Xcode instructions as macOS setup.
- `docs/ubuntu-team-setup.md` contains the Ubuntu setup sequence below,
  with generalized examples and links to the canonical procedures.
- `claude/README.md` updates only the TypeScript LSP prerequisite. Replace
  the unqualified global npm install with a verified, compatible language
  server and TypeScript pair for an explicitly owned global prefix. Point
  to the separate-prefix setup for users preserving an existing global
  compiler. Preserve the surrounding macOS instructions.

This numbered specification is the current deliverable. Any automation,
script, template, or profile change would require new evidence and a scope
decision from the lead before implementation. Keep host identities, local
provisioning scripts, and secret values out of repository examples. The
lead coordinates review of every change under the existing
[specification and plan gates](../../../HERDR.md#specify-and-plan-work)
and [independent review process](../../../HERDR.md#review-and-repair).

## Guide requirements

### Ubuntu prerequisites and setup ownership

1. Start from the verified checkout on the target machine. Give a small APT
   example for missing distro prerequisites such as `git`, `ca-certificates`,
   `curl`, and `python3`. Cover `xz-utils` for the selected archives, `jq`
   for optional checks, and Zsh for users taking a Zsh route. Invoke the
   existing `scripts/check-env.zsh` by path. Its installed interpreter is
   `/bin/sh` in this baseline. Point to official installs for Herdr Core,
   Node.js and npm/npx, and uv. State the Python 3.11+ TOML parser and Node
   checkpoint-helper requirements. Use user-owned tooling or existing
   managed installs and verify the binaries in the intended pane.
   [Ubuntu package management][ubuntu-apt],
   [Herdr Core installation][core-install], [Node.js downloads][node],
   [uv installation][uv].
2. Install or reuse the enabled CLI using the
   [Codex guide](../../../codex/README.md) or
   [Claude Code guide](../../../claude/README.md). Use those guides for
   profile setup, MCP registration, and sign-in. Require the Herdr desktop
   app, graphical session, and working Vulkan only when operating the
   desktop layout on that machine. A headless Core can serve the
   terminal workflow through an authorized desktop operator when layout
   is needed. [Herdr desktop installation][app-install].
3. Give conditional Linux installation sources for enabled capabilities,
   such as the official Go toolchain, the GitHub MCP Server release for
   the selected Linux architecture, and the existing CodeGPT command for
   an authorized committing lead. Explain checksum verification before
   archive execution or extraction. The iOS Simulator MCP depends on
   macOS and Xcode and is omitted from native Ubuntu setup.
   [Go downloads][go], [GitHub MCP Server releases][github-mcp],
   [Xcode system requirements][xcode].
4. For optional Flutter work, verify the official Linux archive against
   its publisher SHA-256 and extract into a fresh location as the SDK user
   when possible. If an administrator extracts it as root, use GNU
   `tar --no-same-owner` so the files take the extracting user's ownership.
   When the SDK is for another account, verify the new SDK tree, transfer
   its ownership to that account, and verify access to the SDK and its
   parent directories before running checks. Confine any ownership
   correction to the new verified SDK tree. Run the SDK Git revision check,
   `flutter --version`, and `dart --version` as the actual SDK user on the
   intended launch route. If Git reports dubious SDK ownership and exits
   128, check the handoff and retry as that user. Keep Git's ownership
   protection in place.
   [Flutter manual installation][flutter-install],
   [GNU tar attributes][tar-attributes], [Git safe.directory][git-safe].
5. Reuse a passing managed environment. Direct missing packages, system
   accounts, restricted wrappers, or display policy changes to the host
   owner. Credential owners provide or rotate secrets in their authorized
   channel. The team lead verifies each used route and owns launch,
   readiness, and review decisions.

### Route and credential propagation

- Reuse [Herdr launch preflight](../../../HERDR.md#launch-preflight) and
  [specification 0003](0003-team-launch-environment.md). Record the Core,
  target machine, checkout, CLI executable, settings and profile, wrapper,
  nonsecret overrides, and authorized argv. Try the direct Core route
  first when appropriate. Verify the offline source checks and
  `command -v` for required subprocesses, including Dart when enabled.
  An absolute CLI path locates the executable while MCP and LSP children
  still rely on the intended launch environment.
- If the direct route lacks tools or environment, show an optional
  same-route Bash wrapper using `/bin/bash -lic 'exec "$@"' herdr-member`.
  The word after the command string is `$0`. Pass the CLI executable and
  complete argument list as positional arguments, including the
  onboarding prompt as one argument. Use the same wrapper, checkout, and
  overrides for the initial `hc exec` and the interactive PTY preflight
  or equivalent actual-pane check. For remote routes, both commands use
  the same `--on` machine and its verified paths. Finish with `hc get`
  to confirm `foreground.argv`, `foreground.cwd`, and live address.
  Bash reads `/etc/profile` and the first readable user login file in its
  documented order. A login file may source `.bashrc`. Actual route
  probes establish what the child inherits. Give Bash and login Zsh
  examples only where tested, and cover sharing nonsecret PATH setup
  between them. A managed credential source can be specific to a shell
  and startup mode. [Bash invocation][bash-cli],
  [Bash startup files][bash-startup].
- Preserve the selected authorization mode and all role argv when changing
  wrapper. Codex keeps `--no-daemon`, the selected `--profile`, and
  `--yolo` only when authorized. Claude keeps its selected
  `CLAUDE_CONFIG_DIR`, `--settings`, authorized permission flags, and
  optional `HERDR_STATUSLINE_LABELS=1`. The installed CLI manuals and
  [Add a member](../../../HERDR.md#add-a-member) govern syntax and
  launch authority.
- Report credential variable names with `set` for nonempty exported
  values or `unset` otherwise from a child on the verified route. When
  a required variable is absent, use the canonical prepared-shell flow.
  Show the user how to enter it silently at a Bash prompt with
  `IFS= read -r -s` and export after a successful read. Recheck from a
  child of that same shell and launch there with the verified argv.
  A fresh `hc exec` probes the Core environment. Keep shell tracing off,
  preserve literal variable references in registration, and keep values
  out of argv, config files, labels, messages, and reports. Existing
  organization-managed credential delivery is an operator input. Any
  changes to that delivery belong to its owner and need separate approval.
  [Claude MCP configuration and environment expansion][claude-mcp].

### Permissions, role bindings, and checkpoints

- Explain the observed Claude root or sudo rejection of bypass mode as a
  startup blocker. Use a user-authorized non-root launch or a manual
  approval-based route. For authorized Claude Auto mode, require account
  and managed-policy support and preserve `--permission-mode auto` and
  the selected role `--settings` file. Leave startup trust and permission
  choices to the operator.
  [Claude Code roles](../../../claude/README.md#roles-and-preferences),
  [Claude Code permissions][claude-permissions].
- Verify effective settings and access in the running session. Bind the
  roster role to the terminal address, live parent, space, checkout, and
  launch profile. Cover the Claude coder and reviewer Git denials and
  the reviewer's editing restrictions and read-only remote access. Use
  a read-only Codex review profile where authorized. Review assignments
  remain read-only, and the lead designates the sole checkout editor for
  an edit turn. Use the existing visible-pane handback if shell
  communication is blocked.
- Install and verify the existing `herdr-context` helper, the CLI's
  trusted `SessionStart` and `PreCompact` hooks, and a fresh task note
  in the assigned checkout. On first use, have the operator inspect and
  trust both Codex hooks in `/hooks` before relying on them. If Codex
  started with an untrusted `SessionStart` hook, start a fresh session
  after trust and record its task. Reuse matching recovery evidence or have
  the lead verify disposable recovery on the same effective route
  before relying on compaction. Use the guide for the safe idle boundary,
  restoring and comparing the task note, the 60% refresh, and the 80%
  stop and compaction procedure.
  [Team onboarding](../../../HERDR.md#onboard-a-member),
  [context checkpoints](../../../HERDR.md#context-checkpoints).

### Verify capabilities on the actual route

- Use [the three verification levels](../../../HERDR.md#three-levels-of-verification)
  to distinguish offline inventory, live tool discovery, and a successful
  representative call. Mark public/keyless and authenticated reads
  explicitly. For required authenticated MCPs, test the intended access
  and reviewer read-only behavior. A missing or rejected credential
  blocks the affected capability. After an authorized rotation, recheck a
  new child, then relaunch or resume the affected CLI in a fresh process
  on the verified route and repeat the live check. Preserve the
  conversation, settings, and role as applicable. Leave optional OAuth
  authorization pending until the user authorizes that capability.
- For TypeScript LSP, install a compatible `typescript-language-server`
  and TypeScript `tsserver` pair in a separate tooling prefix. Use the
  tested 6.1.0 and 6.0.3 pair as a verified example. Expose a standalone
  `typescript-language-server` executable that runs the selected Node and
  resolves modules from the paired installation. Put that executable on
  the intended Claude route's `PATH` while preserving the project's
  existing compiler. Verify the executable selected by `command -v` and
  the Node and `tsserver` actually used there. Run direct stdio LSP
  `initialize` and `textDocument/documentSymbol` on a small fixture, then
  check `documentSymbol` through the active Claude plugin. Record the
  LSP pair and the project compiler version.
  [TypeScript Language Server v6.1.0][typescript-lsp].
- For Playwright MCP, prefer the user's non-root session or an
  operator-managed dedicated browser account with minimal access. Use a
  credential-free child environment, sandboxed headless Chromium, and
  private isolated browser state. Verify the installed version's options
  and use a single applicable MCP registration. Verify the browser user
  and sandbox, then use a fresh profile to list and close its test tabs
  through the actual MCP server. Report a host sandbox prerequisite as
  blocked for browser work and send it to the host owner.
  [Playwright MCP v0.0.86][playwright-mcp],
  [Playwright Chromium sandbox guidance][playwright-sandbox].
- Keep optional capability failures bounded to the profiles and tasks
  that need them. This includes Dart, language servers, browser MCP,
  account-scoped MCPs, and the desktop layout when they are outside the
  roster's work.
- Include a short optional ESXi guest console diagnostic. Inspect the
  guest seat, greeter, and virtual display connector separately from
  Herdr's virtual display. A guest-side connector and DPMS check
  establishes guest scanout status. Confirm the actual remote console view
  from the ESXi or VMRC client independently. Keep persistent GDM and
  hypervisor changes in host-owner procedures.
  [Mutter 50.1 display interface][mutter].

## Acceptance

1. The root README exposes the Ubuntu entry and its existing macOS setup.
   The guide links resolve to the shared preflight, profile, onboarding,
   and checkpoint procedures. The final diff is confined to the spec and
   the three implementation files, with the Claude guide edit confined to
   the TypeScript LSP prerequisite. Check tracked edits for whitespace
   errors and conflict markers with `git diff --check`. Check each new
   Markdown file directly without staging it, for example with
   `git diff --no-index --check -- /dev/null <file>`. Accept exit 0 or the
   normal no-index difference status of 1 when output is empty. Reject
   any diagnostics and any other exit status. [Git diff][git-diff].
2. Examples use portable placeholders and print only credential names and
   presence. A non-agent Bash fixture passes a prompt containing quotes,
   a dollar sign, backticks, a semicolon, and a newline as one exact
   argument. A same-route check distinguishes raw Core resolution,
   login-route resolution, and prepared-shell exported credentials. The
   route examples preserve permission flags and profile selectors.
3. Walk through readiness with a working route, a root Claude bypass
   rejection, a pending user dialog, and an absent optional executable.
   The guide distinguishes blocking the affected capability from blocking
   READY for unrelated work. Verify live identity, role settings, hooks,
   and same-route recovery evidence using the canonical procedure. The
   first-use walkthrough includes Codex `/hooks` and fresh-session
   initialization after late trust. An Ubuntu setup can pass with the
   macOS-only iOS Simulator MCP omitted.
4. Representative checks identify what passed and what remains unproved.
   A keyless Context7 lookup is public. A required authenticated MCP
   succeeds only after an authenticated result. The LSP example verifies
   the standalone executable and its compatible pair on the actual
   launch route, a meaningful symbol result in direct LSP and the active
   Claude plugin, and preservation of the existing project compiler. The
   Claude prerequisite covers both the explicitly owned global-prefix pair
   and the separate-prefix route. The browser example requires an actual
   sandboxed browser call. The optional GUI case distinguishes Herdr
   rendering, guest scanout, and remote client confirmation.
5. The optional Flutter route verifies the official archive hash and
   prefers extraction as the SDK user. For root extraction on behalf of
   a different account, demonstrate the ownership and access handoff in
   the new verified SDK tree after `--no-same-owner` extraction. Confirm
   the SDK Git revision and successful Flutter and Dart version commands
   from the actual SDK user's launch route.
6. During implementation verification, record the tested Ubuntu version,
   CLI and relevant tool versions, route, and command statuses. Reuse
   matching runtime evidence where appropriate and record skipped
   optional or account-dependent checks. Review the frozen specification,
   plan, and implementation separately through the existing Herdr gates.

## Source notes

Context7 was consulted on 2026-12-05 for the GNU Bash manual,
TypeScript Language Server initialization, and Playwright MCP isolation.
The links above point to the primary sources. The versioned language
server and Playwright sources correspond to the tested pair and browser
server. Ubuntu package and Herdr install instructions follow the linked
publisher documentation.

[ubuntu-apt]: https://ubuntu.com/server/docs/how-to/software/package-management/
[core-install]: https://github.com/herdrdev/herdr-core#install
[app-install]: https://github.com/herdrdev/herdr-app#install
[node]: https://nodejs.org/en/download
[uv]: https://docs.astral.sh/uv/getting-started/installation/
[go]: https://go.dev/dl/
[github-mcp]: https://github.com/github/github-mcp-server/releases
[xcode]: https://developer.apple.com/xcode/system-requirements/
[flutter-install]: https://docs.flutter.dev/install/manual
[tar-attributes]: https://www.gnu.org/software/tar/manual/html_node/Attributes.html
[git-safe]: https://git-scm.com/docs/git-config#Documentation/git-config.txt-safedirectory
[bash-cli]: https://www.gnu.org/software/bash/manual/html_node/Invoking-Bash.html
[bash-startup]: https://www.gnu.org/software/bash/manual/html_node/Bash-Startup-Files.html
[claude-mcp]: https://code.claude.com/docs/en/mcp
[claude-permissions]: https://code.claude.com/docs/en/permissions
[typescript-lsp]: https://github.com/typescript-language-server/typescript-language-server/blob/v6.1.0/README.md
[git-diff]: https://git-scm.com/docs/git-diff
[playwright-mcp]: https://github.com/microsoft/playwright-mcp/blob/v0.0.86/README.md
[playwright-sandbox]: https://playwright.dev/docs/docker
[mutter]: https://raw.githubusercontent.com/GNOME/mutter/50.1/data/dbus-interfaces/org.gnome.Mutter.DisplayConfig.xml

<p align="center">
  <img src="./assets/banner.svg" alt="zero-g-harness — cross-platform multi-agent AI coding harness" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Harnesses-Antigravity%20%C2%B7%20Claude%20%C2%B7%20Codex%20%C2%B7%20OpenCode%20%C2%B7%20Pi%20%C2%B7%20Cursor%20%C2%B7%20Copilot-D97706?style=flat-square&labelColor=0C0F14" alt="Supported Harnesses" />
  <img src="https://img.shields.io/badge/OS-Linux%20%C2%B7%20Windows%20%C2%B7%20macOS-1E2633?style=flat-square&labelColor=0C0F14" alt="Linux | Windows | macOS" />
  <img src="https://img.shields.io/badge/Engine-Python%203.9%2B%20Stdlib-1E2633?style=flat-square&labelColor=0C0F14" alt="Python 3.9+ Stdlib" />
  <img src="https://img.shields.io/badge/API%20Keys-Zero%20Extra-1E2633?style=flat-square&labelColor=0C0F14" alt="Zero Extra API Keys" />
  <img src="https://img.shields.io/badge/License-MIT-0284C7?style=flat-square&labelColor=0C0F14" alt="MIT License" />
</p>

<p align="center">
  Local-first engineering harness for <strong>Google Antigravity</strong>, <strong>Claude Code</strong>, <strong>OpenAI Codex</strong>, <strong>OpenCode</strong>, <strong>Pi</strong>, <strong>Cursor</strong>, and <strong>GitHub Copilot</strong> on <strong>Linux, Windows, and macOS</strong>.<br/>
  Cuts shell and repo token burn, enforces deterministic <code>PreToolUse</code> guardrails across shell and MCP tools, and pairs minimal code with distinctive UI craft.
</p>

<p align="center">
  <a href="#why-zero-g-harness">Why</a> &nbsp;·&nbsp;
  <a href="#supported-harnesses--parity-matrix">7-Harness Matrix</a> &nbsp;·&nbsp;
  <a href="#expected-performance--token-savings">Benchmarks</a> &nbsp;·&nbsp;
  <a href="#system-architecture">Architecture</a> &nbsp;·&nbsp;
  <a href="#complete-usage-guide">Quickstart &amp; Profiles</a> &nbsp;·&nbsp;
  <a href="#cli--subagent-reference">CLI Reference</a> &nbsp;·&nbsp;
  <a href="#credits--licenses">Credits</a>
</p>

---

## Why `zero-g-harness`?

Out of the box, serious multi-file AI coding sessions hit predictable friction across every coding harness: verbose shell and test outputs trigger premature context compaction (~135k tokens), huge logs and repositories burn subscription quotas, models hallucinate outdated framework APIs, and engineering rules/hooks drift across tools and operating systems.

<p align="center">
  <img src="./assets/workflow-comparison.svg" alt="Daily engineering loop and comparison of stock setup vs zero-g-harness" width="100%" />
</p>

| Pillar | What It Solves |
| :--- | :--- |
| **Shell Compression (`RTK`)** | Transparent `PreToolUse` hook/plugin filters noisy `git`, build, and test output before it enters the model context across every supported harness. |
| **On-Demand Indexing (`Context Mode` + `Repomix`)** | Keeps large logs, PDFs (local SQLite FTS5), and large repos (Tree-sitter `--compress`) out of chat history. |
| **Live Library Docs (`Context7` + `gemini-api-docs`)** | Zero-install remote MCP servers fetch version-accurate documentation instead of relying on stale model memory. |
| **Anti-Overengineering (`GEMINI.md` + `Ponytail`)** | Cuts unnecessary boilerplate and wrappers while explicitly preserving security and trust-boundary validation. |
| **Distinctive UI Craft (`--with-web`)** | Opt-in `Impeccable` art-direction skill + `DESIGN.md` project contract + hardened `@playwright/mcp --no-webmcp` live browser loop break generic "AI slop" layouts without bloating non-web projects. |
| **Universal Shell & MCP Safety Gates** | `PreToolUse` guardrail (`ai-guard` + OpenCode/Pi TS bridges) blocks `.env`/key leaks and gates destructive calls across POSIX, Windows PowerShell/CMD, and MCP tools (`playwright`, `context-mode`, `repomix`); `ai-check` gates `ai-review`. |
| **Multi-Harness Context Isolation** | Translates scoped subagents (`code-auditor`, `test-runner`, `codebase-explorer`, `code-implementer`) to Antigravity, Claude Code, OpenCode, and Cursor, and routes `ai-review` across `agy`, `claude`, `codex`, `opencode`, `pi`, `cursor-agent`, or `copilot`. |
| **Zero-Token Slash Skills** | Slash-command-only skills (`disable-model-invocation: true`) consume **0 tokens** in the system prompt until explicitly invoked. |
| **Cross-Platform Installer + Health Check** | Unified Python 3 stdlib engine (`install.py` + `install.sh` + `install.ps1`) with automatic Windows non-admin symlink → junction/hardlink/copy fallback and `--doctor` validation. |

---

## Supported Harnesses & Parity Matrix

By default (`--agents auto`), the installer auto-detects every harness present on your machine. Pass `--agents all` or `--agents claude,codex,opencode,pi` to target specific tools explicitly.

| Harness (`--agents` ID) | Global Rules | `PreToolUse` Safety (`ai-guard`) | `RTK` Hook / Plugin | MCP (`Context7`, `Repomix`, `Context Mode`) | Custom Subagents | `ai-review` Headless CLI |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Google Antigravity** (`antigravity`) | `~/.gemini/config/GEMINI.md` | `~/.gemini/config/hooks.json` | `plugins/rtk/hooks.json` | `~/.gemini/config/mcp_config.json` (+ `gemini-api-docs`) | `agents/*.md` (Gemini 4 Neon/Hydrogen) | `agy -p` |
| **Claude Code** (`claude`) | `~/.claude/CLAUDE.md` (managed block) | `~/.claude/settings.json` (`PreToolUse`) | `rtk hook claude` | `~/.claude.json` + `context-mode` plugin | `~/.claude/agents/*.md` (`opus`/`sonnet`/`haiku`) | `claude -p` |
| **OpenAI Codex** (`codex`) | `~/.codex/AGENTS.md` (managed block) | `~/.codex/hooks.json` (`PreToolUse`) | `~/.codex/hooks.json` + `RTK.md` | `~/.codex/config.toml` | Skills + `AGENTS.md` | `codex exec -s read-only` |
| **OpenCode** (`opencode`) | `~/.config/opencode/AGENTS.md` | `plugins/ai-guard.ts` (v1 & v2) | `plugins/rtk.ts` | `opencode.json` + `context-mode` plugin | `agents/*.md` (`mode: subagent`) | `opencode run` |
| **Pi Coding Agent** (`pi`) | `~/.pi/agent/AGENTS.md` | `extensions/ai-guard.ts` (`tool_call`) | `extensions/rtk.ts` | `context-mode` in-process package | Skills + `AGENTS.md` | `pi -p --tools read,grep,find,ls` |
| **Cursor** (`cursor`) | `~/.cursor/rules/zero-g-global.mdc` | `~/.cursor/hooks.json` (`preToolUse`) | `rtk hook cursor` | `~/.cursor/mcp.json` | `~/.cursor/agents/*.md` (`readonly`) | `cursor-agent -p --mode ask` |
| **GitHub Copilot** (`copilot`) | `~/.copilot/copilot-instructions.md` | `~/.copilot/hooks/zero-g-guard*.json` | `hooks/rtk-rewrite.json` | VS Code `User/mcp.json` + `context-mode` | Skills + instructions | `copilot -p -s` |

*(On Windows, `~` resolves to `%USERPROFILE%`, and VS Code `User/mcp.json` resolves to `%APPDATA%\Code\User\mcp.json`.)*

---

## Expected Performance & Token Savings

<p align="center">
  <img src="./assets/savings-chart.svg" alt="Expected token and code savings by layer" width="100%" />
</p>

> [!NOTE]
> The figures above represent **expected gains** derived from each upstream tool's published benchmarks. Combined end-to-end savings for this full harness depend on repository size and workflow. Measure your own local savings anytime with `rtk gain` and `/ctx-stats`.

| Layer / Component | Expected Impact | Basis |
| :--- | :--- | :--- |
| **Context Mode (`SQLite FTS5`)** | **94%–99%** smaller responses on >10 KB tool outputs & docs | `mksglu/context-mode` benchmarks |
| **RTK (`PreToolUse` hook)** | **60%–90%** smaller shell outputs (fewer tokens & slower quota burn) | `rtk-ai/rtk` benchmarks |
| **Repomix (`--compress`)** | **~70%** fewer tokens when mapping large repos via Tree-sitter | `yamadashy/repomix` benchmarks |
| **Ponytail rules** | **~54%** fewer LoC, **~22%** fewer tokens, **~20%** lower cost, **~27%** faster wall-time | `DietrichGebert/ponytail` benchmarks |

---

## System Architecture

<p align="center">
  <img src="./assets/architecture.svg" alt="zero-g-harness system architecture diagram" width="100%" />
</p>

### How the Pieces Fit Together
- **Single Cross-Platform Engine (`install.py` + `bin/ai-*`)**: Zero-dependency Python 3 stdlib scripts power installation, health checks, quality gates, and `PreToolUse` guardrails identically across Linux, Windows (PowerShell/CMD/Git Bash), and macOS.
- **Non-Destructive Multi-Harness Sync**:
  - Uses symlinks on Linux/macOS (and Windows with Developer Mode), automatically falling back to NTFS directory junctions, hardlinks, or copies on non-admin Windows machines.
  - Injects delimited `<!-- zero-g-harness:start -->` blocks into shared instruction files (`CLAUDE.md`, `AGENTS.md`, `copilot-instructions.md`) and merges JSON/TOML hooks & MCP servers in-place so `RTK` `@RTK.md` imports and personal settings are never overwritten.
- **3-Tier Role Separation**:
  - **Tier 1 (Lead Agent / Orchestrator)**: Plans against `AGENTS.md` and `docs/SPEC.md`, executing surgical edits directly on small tasks.
  - **Tier 2 (`codebase-explorer`, `code-implementer`, `test-runner`)**: Scoped subagents for read-only reconnaissance, shell-disabled edits, and RTK-filtered builds/tests.
  - **Tier 3 (`code-auditor` + `ai-review`)**: Fresh-eyes read-only static audit in chat plus single-pass pre-push diff review gated by `ai-check`.

For full architectural trade-offs, skill dependency graphs, and quota playbooks, read [GUIDE.md](./GUIDE.md) and [STRUCTURE.md](./STRUCTURE.md).

---

## Complete Usage Guide

### 1. Prerequisites
- **OS**: Linux, Windows 10/11 (PowerShell 5.1+ / PowerShell 7 / CMD / Git Bash), or macOS
- **Python**: Python 3.9+ (`python3` on Linux/macOS; `py -3` or `python` on Windows — e.g. `winget install Python.Python.3.12`)
- **Git & Node.js**: `git` and Node.js (`npm`/`npx`, for `context-mode`, `repomix`, and `npx skills`)
- **At least one AI coding harness**: Antigravity, Claude Code, Codex CLI, OpenCode, Pi, Cursor, or GitHub Copilot

### 2. Modular Profiles & Install

Compose only the layers your workload needs (0 idle prompt overhead on unused profiles):

| Profile Flag | Included Capabilities | Best For |
| :--- | :--- | :--- |
| *(default)* | `GEMINI.md` rules, `ai-*` CLI tools, `ai-guard` hooks, 4 subagents, `RTK`, `Context Mode`, `Repomix`, `Context7`, `Ponytail` + `Matt Pocock` skills | Full-stack, backend, systems & multi-file repos |
| `--minimal` | Core rules, `ai-*` CLI tools, `ai-guard`, `code-auditor` + `test-runner`, `RTK`, `Ponytail`, remote `Context7` | Fast lightweight setup without local npm MCP servers |
| `--with-optional` | Adds `cpp-embedded-gem5` rule/skill + `/code-tutor` codebase study & defense tutor | C/C++, bare-metal ARM/RISC-V, gem5 & large-repo onboarding |
| `--with-web` (`--web`) | Adds `Impeccable` UI design skill + `@playwright/mcp --no-webmcp` + `ai-init --web` (`DESIGN.md`) | Frontend & full-stack web apps with domain-specific visual identity |

#### Linux / macOS / Git Bash
```bash
git clone https://github.com/vincenzopioaltieri/zero-g-harness.git
cd zero-g-harness

# Option A — Auto-detect installed harnesses (full setup: rules, hooks, MCP, RTK, Context Mode, Repomix, skills)
./install.sh

# Option B — Target specific harnesses or add modular profiles (--with-optional, --with-web)
./install.sh --agents claude,codex,opencode,pi
./install.sh --agents all --with-optional --with-web

# Option C — Lightweight profile (rules, RTK, Ponytail, ai-*, core subagents, remote Context7 MCP)
./install.sh --minimal

# Local configs, hooks, shims & MCP only (skip upstream network installs)
./install.sh --links-only --with-optional
```

#### Windows (PowerShell)
```powershell
git clone https://github.com/vincenzopioaltieri/zero-g-harness.git
cd zero-g-harness

# Option A — Auto-detect installed harnesses (adds %USERPROFILE%\.local\bin + .cmd shims to User PATH)
.\install.ps1

# Option B — Target specific harnesses + optional C/C++/embedded/code-tutor or web/UI modules
.\install.ps1 --agents antigravity,claude,codex,opencode,pi,cursor --with-optional --with-web

# Option C — Lightweight profile
.\install.ps1 --minimal
```

> [!IMPORTANT]
> - **No Admin rights or Windows Developer Mode required**: when `os.symlink` is restricted on Windows, the installer automatically falls back to NTFS directory junctions, file hardlinks, or synced copies, and wraps stdio MCP servers (`repomix`, `context-mode`) via `cmd /c` so `.cmd` binaries never fail with `ENOENT`.
> - **Out-of-band backups**: replaced files are backed up under `~/.zero-g-harness/backups/<timestamp>/` so agents never scan stray `.bak` files as duplicate skills/rules.

### 3. Activate & Verify

1. Reload your IDE or CLI session (e.g. `Developer: Reload Window` in VS Code/Cursor, `/skills reload` in `agy`, or restart `claude`/`codex`/`opencode`/`pi`).
2. Run the cross-platform health check:

```bash
./install.sh --doctor          # Linux / macOS / Git Bash
.\install.ps1 --doctor         # Windows PowerShell
./install.sh --agents all --doctor
```

### 4. Daily Workflows

#### A. Onboard Any Repository (Universal `AGENTS.md`)
```bash
cd /path/to/your-project
ai-init          # standard repo
ai-init --web    # web/frontend repo: also scaffolds DESIGN.md and links it in AGENTS.md
```
`ai-init` creates `AGENTS.md` (plus `DESIGN.md` when `--web` is passed), scaffolds `.agents/{rules,skills,agents}`, and creates local git-excluded `GEMINI.md` and `CLAUDE.md` links pointing to `AGENTS.md` — so **all 7 harnesses** read the exact same project instructions without polluting `git status`.

#### B. Spec-First TDD Development
1. Align requirements & architecture before coding:
   > *"`/grill-with-docs` to resolve all edge cases, then generate `docs/SPEC.md` with `/to-spec` and break it into atomic tasks with `/to-tickets`."*
2. Implement one ticket at a time:
   > *"Implement Ticket 1 with `/tdd` following `ponytail`, and delegate test runs to `test-runner`."*

#### C. Explore Large Repositories or Heavy Logs
> *"Map this repository with compressed Repomix (`pack_codebase`) and locate entry points with `codebase-explorer`. Index `build/output.log` with `ctx_index` and search root causes with `ctx_search`. Use `Context7` for up-to-date library docs."*

#### D. Parallel Worktrees & Gated Multi-Harness Code Review
```bash
# Isolate a feature or refactor in a parallel Git worktree
ai-worktree refactor-auth

# Run deterministic quality gates (gitleaks + Lint -> Typecheck -> Build -> Test from AGENTS.md)
ai-check

# Run quality gates + single-pass fresh-eyes review (auto-detects CLI or choose explicitly)
ai-review                                         # auto-detects agy -> claude -> codex -> opencode -> pi -> cursor -> copilot
ai-review main --harness claude                   # review against main using Claude Code
ai-review main --harness codex --spec docs/SPEC.md
ai-review --harness pi
```

### 5. Maintenance & Uninstall

```bash
./install.sh --doctor      # Health check (or .\install.ps1 --doctor on Windows)
./install.sh --update      # Update global npm MCP servers, plugins, and global skills
./install.sh --uninstall   # Detach links into standalone copies and clean managed hooks/blocks
rtk gain                   # Measure real shell token savings
```

---

## CLI & Subagent Reference

<details>
<summary><strong>Repository Layout</strong></summary>

```text
zero-g-harness/
├── assets/                          # Vector graphics (banner, architecture, savings chart, workflow)
├── bin/                             # Cross-platform Python 3 stdlib CLI tools (.cmd shims on Windows)
│   ├── ai-check                     # Deterministic quality gates (AGENTS.md or auto-detected toolchain)
│   ├── ai-guard                     # Universal PreToolUse guardrail (POSIX + Windows PowerShell/CMD)
│   ├── ai-init                      # Scaffolds AGENTS.md + git-excluded GEMINI.md & CLAUDE.md + .agents/
│   ├── ai-review                    # Gated fresh-eyes diff review across agy/claude/codex/opencode/pi/cursor/copilot
│   └── ai-worktree                  # Creates feat/<name> worktree in ../<repo>-<name> + runs ai-init
├── config/
│   ├── GEMINI.md                    # Canonical global engineering & safety rules
│   ├── hooks.json                   # Antigravity PreToolUse hook manifest
│   ├── mcp_config.json              # Canonical MCP server definitions
│   ├── agents/                      # Canonical 4 subagent definitions (transpiled per harness)
│   │   ├── codebase-explorer.md
│   │   ├── code-implementer.md
│   │   ├── test-runner.md
│   │   └── code-auditor.md
│   ├── plugins/                     # In-process TypeScript guardrail bridges delegating to ai-guard
│   │   ├── opencode-ai-guard.ts     # OpenCode v1 & v2 execute.before plugin
│   │   └── pi-ai-guard.ts           # Pi / Oh My Pi tool_call extension
│   ├── templates/
│   │   ├── AGENTS.md.template
│   │   └── DESIGN.md.template       # Visual contract scaffolded by ai-init --web
│   └── optional/                    # Installed with --with-optional
│       ├── rules/cpp-embedded-gem5.md
│       └── skills/code-tutor/{SKILL.md,STUDY-INDEX.md}
├── install.py                       # Cross-platform, multi-harness installer & doctor engine
├── install.sh                       # POSIX / Linux / macOS / Git Bash entrypoint
├── install.ps1                      # Native Windows PowerShell entrypoint
├── GUIDE.md                         # Full operational guide, prompts & troubleshooting playbook
├── STRUCTURE.md                     # Technical filesystem map across OSes & harnesses
└── LICENSE                          # MIT License
```

</details>

<details>
<summary><strong>Installer Options & CLI Helpers</strong></summary>

| Command / Flag | Description |
| :--- | :--- |
| `./install.sh` / `.\install.ps1` | Auto-detects installed harnesses and installs configs, hooks, shims, MCP, RTK, and skills |
| `--agents <auto\|all\|list>` | Target `auto` (default), `all`, or comma-separated IDs (`antigravity,claude,codex,opencode,pi,cursor,copilot`) |
| `--minimal` | Lightweight core: global rules, `RTK`, `Ponytail`, `ai-*`, `code-auditor` + `test-runner`, remote `context7` MCP |
| `--with-optional` | Also installs `cpp-embedded-gem5` rule/skill and `code-tutor` skill across target harnesses |
| `--with-web` (`--web`) | Also installs `Impeccable` frontend design skill and registers `@playwright/mcp` across target harnesses |
| `--links-only` | Applies local configs, hooks, subagents, `.cmd` shims, and MCP files without running upstream installers |
| `--doctor` | Read-only cross-platform health check across CLI shims, JSON/TOML, `ai-guard --self-test`, `RTK`, and active harnesses |
| `--update` | Updates global `npm` tools (`context-mode`, `repomix`, `@ast-grep/cli`), `RTK`, `gemini-skills`, global `npx skills`, and re-applies hooks/configs |
| `--uninstall` | Detaches symlinks/junctions into standalone copies and removes managed rule blocks & `ai-guard` hooks |
| `ai-init [--web]` | Initializes `AGENTS.md` (+ `DESIGN.md` with `--web`), git-excluded `GEMINI.md` & `CLAUDE.md` aliases, and `.agents/{rules,skills,agents}` |
| `ai-check` | Runs `gitleaks` (if installed) + Lint/Typecheck/Build/Test from `AGENTS.md` or auto-detected Cargo/Go/Node/Python/CMake |
| `ai-guard` | Universal `PreToolUse` guardrail (`--agent auto\|antigravity\|claude\|codex\|cursor\|copilot-cli\|vscode\|json`, `--self-test`) |
| `ai-review [ref] [--harness h]` | Runs `ai-check`, then single-pass review via `agy`, `claude`, `codex`, `opencode`, `pi`, `cursor-agent`, or `copilot` |
| `ai-worktree <name> [--web]` | Creates branch `feat/<name>` in `../<repo>-<name>` and runs `ai-init` (forwarding `--web` if set) inside it |

</details>

<details>
<summary><strong>Platform & Harness Gotchas Already Handled</strong></summary>

- **Windows non-admin symlinks & `.cmd` stdio MCP spawning**: Automatically falls back from symlinks to NTFS junctions/hardlinks/copies when Windows Developer Mode is off, generates `.cmd` shims in `%USERPROFILE%\.local\bin`, and wraps Windows stdio MCP commands (`cmd /c repomix --mcp`) to prevent `spawn ENOENT`.
- **Windows PowerShell & CMD guardrails**: `ai-guard` normalizes Windows drive paths (`C:\...`, `%USERPROFILE%\...`, `$env:USERPROFILE`) and catches PowerShell/CMD readers (`Get-Content`, `gc`, `type`, `Select-String`, `Copy-Item`) and destructive commands (`Remove-Item -Recurse -Force`, `rmdir /s`, `winget install`).
- **Coexistence with `rtk init -g`**: Shared instruction files (`CLAUDE.md`, `AGENTS.md`, `copilot-instructions.md`) use delimited `<!-- zero-g-harness:start -->` blocks rather than repo symlinks so `rtk`'s `@RTK.md` injections never dirty `git status`.
- **RTK on Windows**: Installed via `winget install -e --id rtk-ai.rtk` (or `cargo install --git https://github.com/rtk-ai/rtk --branch master rtk` — never `cargo install rtk`, which is an unrelated crate).
- **RTK inside Antigravity Linux Terminal Sandbox (`exit 127`)**: On Linux, copy `rtk` to `/usr/local/bin/rtk` (`sudo install -m 755 "$(command -v rtk)" /usr/local/bin/rtk`) because Antigravity's Linux sandbox hides `$HOME`.
- **Duplicate VS Code MCP processes**: When Antigravity and Copilot coexist on the same machine, `install.py` avoids duplicating local stdio `repomix` inside VS Code's `User/mcp.json`.

</details>

---

## Credits & Licenses

This repository contains only original configuration files, custom subagents, vector graphics, TypeScript hook bridges, and Python/shell wrappers, licensed under the **[MIT License](./LICENSE)** (`Copyright (c) 2026 vincenzopioaltieri`). Third-party tools and skills are installed directly from their official upstream repositories during setup:

- [RTK (Rust Token Killer)](https://github.com/rtk-ai/rtk) — Apache-2.0 / BUSL-1.1
- [Context Mode](https://github.com/mksglu/context-mode) — Elastic License 2.0 (ELv2)
- [Repomix](https://github.com/yamadashy/repomix) — MIT License
- [Context7](https://github.com/upstash/context7) — MIT License
- [Google Gemini Skills](https://github.com/google-gemini/gemini-skills) — Apache-2.0 License
- [Matt Pocock Skills](https://github.com/mattpocock/skills) — MIT License
- [Ponytail](https://github.com/DietrichGebert/ponytail) — MIT License
- [Impeccable](https://github.com/pbakaus/impeccable) *(optional `--with-web`)* — Apache-2.0 License
- [Playwright MCP](https://github.com/microsoft/playwright-mcp) *(optional `--with-web`)* — Apache-2.0 License

*Disclaimer: This is an independent community configuration and is not affiliated with or endorsed by Google, DeepMind, Anthropic, OpenAI, Anysphere, or GitHub.*

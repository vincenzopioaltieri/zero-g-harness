<p align="center">
  <img src="./assets/banner.svg" alt="zero-g-harness banner" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Antigravity-VS%20Code%20%2B%20agy%20CLI-38BDF8?style=flat-square" alt="Antigravity VS Code + agy CLI" />
  <img src="https://img.shields.io/badge/Platform-Linux-1E293B?style=flat-square&logo=linux&logoColor=white" alt="Linux" />
  <img src="https://img.shields.io/badge/Plan-Google%20AI%20Pro-818CF8?style=flat-square" alt="Google AI Pro" />
  <img src="https://img.shields.io/badge/API%20Keys-Zero%20Extra-34D399?style=flat-square" alt="Zero Extra API Keys" />
  <img src="https://img.shields.io/badge/License-MIT-A78BFA?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  A local-first, dotfiles-style multi-agent coding harness for <strong>Google Antigravity</strong> (unified across <strong>VS Code</strong> and <strong><code>agy</code> CLI</strong> on Linux). Built to cut token burn, isolate context, prevent over-engineering, and maximize your <strong>Google AI Pro</strong> quota with <strong>zero external API keys</strong>.
</p>

<p align="center">
  <a href="#why-zero-g-harness">Why</a> •
  <a href="#expected-performance--token-savings">Expected Savings</a> •
  <a href="#system-architecture">Architecture</a> •
  <a href="#complete-usage-guide">Usage Guide</a> •
  <a href="#cli--subagent-reference">CLI Reference</a> •
  <a href="#credits--licenses">Credits</a>
</p>

---

## Why `zero-g-harness`?

Out of the box, serious multi-file coding sessions in Antigravity hit predictable friction: verbose shell and test outputs trigger context compaction (~135k tokens), huge logs and repositories burn 5-hour/weekly quota limits, models hallucinate outdated framework APIs, and local customizations drift between VS Code and `agy` CLI.

<p align="center">
  <img src="./assets/workflow-comparison.svg" alt="Daily engineering loop and comparison of stock setup vs zero-g-harness" width="100%" />
</p>

| Pillar | What It Solves |
| :--- | :--- |
| **Shell Compression (`RTK`)** | Transparent `PreToolUse` plugin hook filters noisy `git`, build, and test output before it enters the model context. |
| **On-Demand Indexing (`Context Mode` + `Repomix`)** | Keeps large logs, PDFs (local SQLite FTS5), and large repos (Tree-sitter `--compress`) out of chat history. |
| **Live Library Docs (`Context7` + `gemini-api-docs`)** | Zero-install remote MCP servers fetch version-accurate documentation instead of relying on stale model memory. |
| **Anti-Overengineering (`GEMINI.md` + `Ponytail`)** | Cuts unnecessary boilerplate and wrappers while explicitly preserving security and trust-boundary validation. |
| **Context Isolation & Multi-Pool Quota Routing** | Pairs `Orchestrator (Neon)` + `Gemini 4 Hydrogen` for fast development, `code-auditor` (`gemini-4-neon-high`) for read-only audits, and `ai-review` (`claude-opus-5-5-high`) on the separate Claude/GPT quota pool. |
| **Deterministic Safety & Quality Gates** | `PreToolUse` hook (`ai-guard`) blocks secret leaks and gates destructive commands; `ai-check` enforces lint/typecheck/tests before `ai-review` spends Claude quota. |
| **Zero-Token Slash Skills** | Slash-command-only skills (`disable-model-invocation: true`) consume **0 tokens** in the system prompt until explicitly invoked. |
| **Git-Synced Dotfiles + Health Check** | Symlinks keep VS Code, `agy` CLI, and Git automatically synchronized; `./install.sh --doctor` detects broken links, stray backups, unmapped subagent tools, or deprecated model IDs. |

---

## Expected Performance & Token Savings

<p align="center">
  <img src="./assets/savings-chart.svg" alt="Expected token and code savings by layer" width="100%" />
</p>

> [!NOTE]
> The figures above represent **expected gains** derived from each upstream tool's published benchmarks. Combined end-to-end savings for this full harness have **not yet been formally benchmarked in the field** and depend on repository size and workflow. Measure your own local savings anytime with `rtk gain` and `/ctx-stats`.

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
- **Unified Global Config (`~/.gemini/config/`)**: All rules, agents, MCP servers, plugins, and skills live in one place shared identically by VS Code and `agy` CLI (no fragmented CLI-only skill directories).
- **3-Tier Role Separation**:
  - **Tier 1 (`Orchestrator (Neon)`)**: Plans read-only with Gemini 4 Neon and executes quickly with Gemini 4 Hydrogen.
  - **Tier 2 (`codebase-explorer`, `code-implementer`, `test-runner`)**: Scoped subagents for read-only reconnaissance, isolated edits, and RTK-filtered builds/tests.
  - **Tier 3 (`code-auditor` + `ai-review`)**: Fresh-eyes read-only audit on `gemini-4-neon-high` and single-pass pre-push diff review on `claude-opus-5-5-high` (separate Claude/GPT quota pool).
- **Pragmatic Compression**: **RTK** runs automatically on every shell command; **Context Mode** and **Repomix** are lazy-loaded MCP servers meant for large repos, PDFs, or bulky logs rather than small scripts.

For full architectural trade-offs, skill dependency graphs, and quota fallback playbooks, read [GUIDE.md](./GUIDE.md) and [STRUCTURE.md](./STRUCTURE.md).

---

## Complete Usage Guide

### 1. Prerequisites
- **OS**: Linux (tested on Pop!\_OS 24.04)
- **Antigravity**: [Google Antigravity](https://antigravity.google) VS Code extension and/or `agy` CLI
- **Runtime**: Node.js & `npm`/`npx` (for `context-mode`, `repomix`, and upstream skill installers)

### 2. Install

```bash
git clone https://github.com/vincenzopioaltieri/zero-g-harness.git
cd zero-g-harness

# Option A — Full setup (all symlinks + RTK, Context Mode, Repomix, Context7, Gemini Skills, Ponytail, Matt Pocock)
./install.sh

# Option B — Lightweight profile (GEMINI.md, RTK, Ponytail, ai-*, code-auditor, test-runner, remote docs MCP only)
./install.sh --minimal

# Add optional modules (C/C++/ARM Cortex-M3/RISC-V/gem5 rule + codebase/AI study tutor skill)
./install.sh --with-optional

# Symlinks & mcp_config.json only (if upstream tools are already installed)
./install.sh --links-only --with-optional
```

> [!IMPORTANT]
> Existing non-symlink files in `~/.gemini/config/` and `~/.local/bin/` are **automatically backed up** out-of-band under `~/.gemini/backups/<timestamp>/` (preventing Antigravity from scanning `.bak` files as duplicate skills/rules). `mcp_config.json` is copied rather than symlinked so MCP installers cannot break links during atomic rewrites.

### 3. Activate & Verify

1. Reload Antigravity:
   - **VS Code**: `Ctrl+Shift+P` → **`Developer: Reload Window`**
   - **`agy` CLI**: `/skills reload`
2. Select **`Orchestrator (Neon)`** in VS Code (or `/model` in `agy`).
3. Run the built-in health check:

```bash
./install.sh --doctor
```

`--doctor` verifies all symlinks, validates `hooks.json` and `mcp_config.json` syntax, runs `ai-guard --self-test`, checks subagent `tools:` allowlists, scans for token-wasting stray backups, confirms `rtk` (`rtk gain` + sandbox visibility), and validates every model ID in `config/agents/*.md` and `bin/ai-review` live against `agy models`.

### 4. Daily Workflows

#### A. Onboard a New Repository
```bash
cd /path/to/your-project
ai-init
```
Fill in your real Build/Test/Lint commands inside `AGENTS.md` (a local git-excluded `GEMINI.md -> AGENTS.md` symlink and `.agents/` folder are created automatically).

#### B. Spec-First TDD Development
1. Align requirements & architecture before coding:
   > *"`/grill-with-docs` to resolve all edge cases, then generate `docs/SPEC.md` with `/to-spec` and break it into atomic tasks with `/to-tickets`."*
2. Implement one ticket at a time:
   > *"Implement Ticket 1 with `/tdd` following `ponytail.md`, and delegate test runs to `test-runner`."*

#### C. Explore Large Repositories or Heavy Logs
> *"Map this repository with compressed Repomix (`pack_codebase`) and locate entry points with `codebase-explorer`. Index `build/output.log` with `ctx_index` and search root causes with `ctx_search`. Use `Context7` for up-to-date library docs."*

#### D. Parallel Features & Adversarial Pre-Push Review
```bash
# Isolate a feature or refactor in a parallel Git worktree
ai-worktree refactor-auth

# Run deterministic quality gates (Lint -> Typecheck -> Build -> Test from AGENTS.md)
ai-check

# Before pushing: run quality gates + single-pass fresh-eyes review on the Claude/GPT quota pool
ai-review                          # reviews git diff HEAD + untracked files
ai-review main --spec docs/SPEC.md # reviews against main and docs/SPEC.md
```

### 5. Maintenance, Local Overrides & Uninstall

```bash
./install.sh --doctor      # Health check (symlinks, RTK, MCP JSON, live agy models)
./install.sh --update      # Update global MCP servers & git plugins
./install.sh --uninstall   # Detach symlinks into standalone copies (safe before deleting repo)
rtk gain                   # Measure real shell token savings (do NOT rely on rtk init --show)
```

> [!TIP]
> **Personal preferences without Git conflicts:** Create an untracked `~/.gemini/config/rules/local.md` (with `trigger: always_on` YAML frontmatter) for personal rules such as a non-English response language — your `config/GEMINI.md` symlink stays cleanly synced with `git pull`.

---

## CLI & Subagent Reference

<details>
<summary><strong>Repository Layout & Symlink Map</strong></summary>

```text
zero-g-harness/
├── assets/                          # Vector graphics (banner, architecture, savings chart, workflow)
├── bin/
│   ├── ai-check                     # -> ~/.local/bin/ai-check (deterministic quality gates)
│   ├── ai-guard                     # -> ~/.local/bin/ai-guard (PreToolUse secret & safety guardrail)
│   ├── ai-init                      # -> ~/.local/bin/ai-init
│   ├── ai-review                    # -> ~/.local/bin/ai-review (gated fresh-eyes review on Claude Opus 5.5 High)
│   └── ai-worktree                  # -> ~/.local/bin/ai-worktree
├── config/
│   ├── GEMINI.md                    # -> ~/.gemini/config/GEMINI.md
│   ├── hooks.json                   # -> ~/.gemini/config/hooks.json (registers ai-guard on PreToolUse)
│   ├── mcp_config.json              # Copied to ~/.gemini/config/mcp_config.json
│   ├── agents/                      # -> ~/.gemini/config/agents/*.md
│   │   ├── codebase-explorer.md     # gemini-4-hydrogen-low  | shell: off  | read-only
│   │   ├── code-implementer.md      # gemini-4-hydrogen-high | shell: off  | read/write
│   │   ├── test-runner.md           # gemini-4-hydrogen-low  | shell: auto | RTK-filtered
│   │   └── code-auditor.md          # gemini-4-neon-high     | shell: off  | read-only audit
│   ├── templates/
│   │   └── AGENTS.md.template       # -> ~/.gemini/config/templates/AGENTS.md.template
│   └── optional/                    # Installed with --with-optional
│       ├── rules/cpp-embedded-gem5.md
│       └── skills/code-tutor/{SKILL.md,STUDY-INDEX.md}
├── install.sh                       # Idempotent installer (--minimal, --links-only, --with-optional, --doctor, --update, --uninstall)
├── GUIDE.md                         # Full operational guide, prompts & quota fallback playbook
├── STRUCTURE.md                     # Technical filesystem audit & skill dependency graph
└── LICENSE                          # MIT License
```

</details>

<details>
<summary><strong><code>install.sh</code> Options & CLI Helpers</strong></summary>

| Command / Flag | Description |
| :--- | :--- |
| `./install.sh` | Full install: symlinks + `mcp_config.json` + upstream tools & skills |
| `./install.sh --minimal` | Lightweight core: `GEMINI.md`, `RTK`, `Ponytail`, `ai-*`, `code-auditor`, `test-runner`, remote docs MCP (`context7` + `gemini-api-docs`) |
| `./install.sh --with-optional` | Also links `cpp-embedded-gem5.md` rule and `code-tutor` skill |
| `./install.sh --links-only` | Creates symlinks & copies `mcp_config.json` without reinstalling upstream packages |
| `./install.sh --doctor` | Read-only health check across symlinks, JSON, RTK, binaries, and live `agy models` |
| `./install.sh --update` | Updates global `npm` MCP servers (`context-mode`, `repomix`) and `gemini-skills` git repo |
| `./install.sh --uninstall` | Replaces repo symlinks with standalone file copies before moving or deleting the repo |
| `ai-init` | Initializes `AGENTS.md`, git-excluded `GEMINI.md` & `.agents/study/` (works in worktrees), and `.agents/{rules,skills,agents}` |
| `ai-check` | Runs deterministic quality gates (`gitleaks` if installed + Lint/Typecheck/Build/Test from `AGENTS.md` or toolchain fallback) |
| `ai-guard` | Deterministic `PreToolUse` hook blocking `.env`/key leaks (`deny`) and gating destructive commands (`force_ask`/`ask`) |
| `ai-review [ref] [--spec f]` | Runs `ai-check`, then single-pass fresh-eyes review (including untracked files & spec) on `claude-opus-5-5-high` with live fallback |
| `ai-worktree <name>` | Creates branch `feat/<name>` in `../<repo>-<name>` and runs `ai-init` inside it |

</details>

<details>
<summary><strong>Known Antigravity Gotchas Already Handled</strong></summary>

- **RTK inside Antigravity Terminal Sandbox (`exit 127`)**: Antigravity's sandbox hides `$HOME` (including `~/.local/bin/rtk`) while `PreToolUse` hooks run on the host. Copy the binary to a standard system path (`sudo install -m 755 "$(command -v rtk)" /usr/local/bin/rtk`) so sandboxed commands rewritten to `rtk ...` always resolve.
- **RTK verification**: `rtk init --show` reports `[--] Hook: not found` because it only checks Claude Code / OpenCode / Cursor paths. Always verify RTK in Antigravity with **`rtk gain`** (or `./install.sh --doctor`).
- **RTK install flag**: `install.sh` uses `rtk init -g --agent antigravity` (global plugin under `~/.gemini/config/plugins/rtk/`) and avoids `rtk init -g --gemini` (which targets Gemini CLI's `~/.gemini/settings.json`).
- **VS Code integration**: Use the native Antigravity VS Code extension rather than `agy acp` (ACP does not apply plugin `PreToolUse` hooks).
- **Copilot migration banner**: If VS Code prompts to migrate `context-mode` to `~/.copilot/mcp-config.json`, click **`Ignore`** to avoid duplicate MCP server processes.

</details>

---

## Credits & Licenses

This repository contains only original configuration files, custom subagents, vector graphics, and shell wrappers, licensed under the **[MIT License](./LICENSE)** (`Copyright (c) 2026 vincenzopioaltieri`). Third-party tools and skills are installed directly from their official upstream repositories during setup:

- [RTK (Rust Token Killer)](https://github.com/rtk-ai/rtk) — Apache-2.0 / BUSL-1.1
- [Context Mode](https://github.com/mksglu/context-mode) — Elastic License 2.0 (ELv2)
- [Repomix](https://github.com/yamadashy/repomix) — MIT License
- [Context7](https://github.com/upstash/context7) — MIT License
- [Google Gemini Skills](https://github.com/google-gemini/gemini-skills) — Apache-2.0 License
- [Matt Pocock Skills](https://github.com/mattpocock/skills) — MIT License
- [Ponytail](https://github.com/DietrichGebert/ponytail) — MIT License

*Disclaimer: This is an independent community configuration and is not affiliated with or endorsed by Google, DeepMind, or Anthropic.*

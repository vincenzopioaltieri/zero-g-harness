# Complete Operational Guide — `zero-g-harness`

This guide documents the architecture, cross-platform installation, multi-harness internals, daily commands, workflow prompts, quota fallback strategy, and troubleshooting procedures for **`zero-g-harness`** across **Linux, Windows, and macOS** and all 7 supported AI coding harnesses (**Google Antigravity**, **Claude Code**, **OpenAI Codex**, **OpenCode**, **Pi**, **Cursor**, and **GitHub Copilot**).

> For the detailed technical filesystem map, wire contracts, and skill dependency graph, see [STRUCTURE.md](./STRUCTURE.md).

---

## 1. Key Benefits

* **Major token & context savings (staying below the ~135k auto-compaction threshold)**:
  * **RTK** transparently intercepts shell commands (`git`, `ls`, `grep`, `pytest`, `cargo`, `cmake`, `npm`) via `PreToolUse` hooks/plugins, compressing verbose logs and stack traces before they reach the model context.
  * **Context Mode** runs heavy commands in a local sandbox and indexes large files/documents into per-project **SQLite FTS5** databases (`~/.context-mode/projects/`), returning only matching excerpts.
  * **Repomix** packs large repositories using **Tree-sitter `--compress`** syntax trees instead of raw source code.
* **Cross-platform & multi-harness portability**:
  * Powered by zero-dependency **Python 3 stdlib** (`install.py` + `bin/ai-*`) with native POSIX (`install.sh`) and Windows PowerShell (`install.ps1`) entrypoints, `.cmd` shims, and automatic non-admin symlink → junction/hardlink/copy fallbacks.
  * Keeps a single canonical rule set (`config/GEMINI.md`), single `PreToolUse` policy engine (`bin/ai-guard`), and single repository `AGENTS.md` (with git-excluded `GEMINI.md` and `CLAUDE.md` aliases) synchronized across Antigravity, Claude Code, Codex, OpenCode, Pi, Cursor, and Copilot.
* **Minimal code without over-engineering**:
  * Global rules and `Ponytail` enforce minimalism, surgical edits, security checks, and explicit reporting of skipped work and risks.
  * Optional `cpp-embedded-gem5` activates on C/C++, ARM Cortex-M3, RISC-V, and gem5 simulation projects.
* **Low-overhead modular skills**:
  * Slash-command-only skills (`disable-model-invocation: true`) consume **0 tokens** in the system prompt until explicitly invoked.

---

## 2. Three-Tier Multi-Agent Architecture

The system uses **context isolation** so the main conversation is never flooded by build logs, raw exploration output, or intermediate retries.

```text
                       ┌──────────────────────────────────────┐
                       │   TIER 1: LEAD AGENT / ORCHESTRATOR  │
                       │  • Antigravity: Orchestrator (Neon)  │
                       │  • Claude / Codex / OpenCode / Pi /  │
                       │    Cursor / Copilot primary agent    │
                       │  • Reads AGENTS.md / docs/SPEC.md    │
                       └──────────────────┬───────────────────┘
                                          │
          ┌───────────────────────────────┼───────────────────────────────┐
          ▼                               ▼                               ▼
┌───────────────────┐           ┌───────────────────┐           ┌───────────────────┐
│ codebase-explorer │           │ code-implementer  │           │    test-runner    │
│ Fast / Low tier   │           │ Coding tier       │           │ Fast / Low tier   │
│ • Read-only       │           │ • File edits only │           │ • Shell enabled   │
│ • Maps file:line  │           │ • Shell: disabled │           │ • RTK-filtered    │
│ • Shell: disabled │           │ • Scoped patches  │           │ • Max 3 lines OK  │
└───────────────────┘           └───────────────────┘           └───────────────────┘
                                          │
                                          ▼
                       ┌──────────────────────────────────────┐
                       │   TIER 3: VALIDATION & AUDIT         │
                       │  • ai-check (Deterministic Gates)    │
                       │  • code-auditor (Read-only Audit)    │
                       │  • ai-review (Gated CLI Diff Review  │
                       │    via agy/claude/codex/opencode/pi) │
                       └──────────────────────────────────────┘
```

### Subagent Translation Across Harnesses
`install.py` translates the canonical definitions in `config/agents/*.md` into each harness's native subagent schema:
- **Antigravity (`~/.gemini/config/agents/*.md`)**: Native Cortex `tools:` allowlist and Gemini 4 Neon/Hydrogen model routing.
- **Claude Code (`~/.claude/agents/*.md`)**: Native `tools` + `disallowedTools` (`Edit, Write, Bash` blocked on read-only agents) + `opus`/`sonnet`/`haiku` tier routing.
- **OpenCode (`~/.config/opencode/agents/*.md`)**: Native `mode: subagent` with `permission:` map denying `edit` and/or `bash` per role.
- **Cursor (`~/.cursor/agents/*.md`)**: Native subagent markdown with `readonly: true` on `code-auditor` and `codebase-explorer`.
- **Codex / Pi / Copilot**: Share global `AGENTS.md` / `copilot-instructions.md`, skills, `ai-guard`, and headless `ai-review`.

---

## 3. Cross-Platform Filesystem Map

*(On Windows, `~` maps to `%USERPROFILE%`, and VS Code `User/mcp.json` maps to `%APPDATA%\Code\User\mcp.json`.)*

```text
~/.local/bin/                             # CLI tools on PATH (Linux/macOS + Windows User PATH)
├── ai-check  (+ ai-check.py/.cmd on Win) # Deterministic quality gates (AGENTS.md / auto-detected)
├── ai-guard  (+ ai-guard.py/.cmd on Win) # Universal PreToolUse secret & destructive-command guardrail
├── ai-init   (+ ai-init.py/.cmd on Win)  # Scaffolds AGENTS.md + GEMINI.md & CLAUDE.md aliases + .agents/
├── ai-review (+ ai-review.py/.cmd on Win)# Gated multi-harness fresh-eyes diff review
└── ai-worktree (+ .py/.cmd on Win)       # Creates feat/<name> worktree + runs ai-init

~/.zero-g-harness/
├── templates/AGENTS.md.template          # Canonical project template used by ai-init on all harnesses
├── templates/DESIGN.md.template          # Visual design contract scaffolded by ai-init --web
└── backups/<timestamp>/                  # Out-of-band backups (never scanned as skills/rules)

Per-Harness Global Roots (installed for detected or --agents selected harnesses):
├── ~/.gemini/config/                     # Antigravity (GEMINI.md, hooks.json, mcp_config.json, agents/, rules/, skills/)
├── ~/.claude/ + ~/.claude.json           # Claude Code (CLAUDE.md, settings.json, agents/, rules/, skills/, MCP)
├── ~/.codex/                             # OpenAI Codex (AGENTS.md, hooks.json, config.toml, skills/)
├── ~/.config/opencode/                   # OpenCode (AGENTS.md, opencode.json, plugins/ai-guard.ts, agents/, skills/)
├── ~/.pi/agent/                          # Pi Coding Agent (AGENTS.md, extensions/ai-guard.ts, skills/)
├── ~/.cursor/                            # Cursor (rules/*.mdc, hooks.json, mcp.json, agents/, skills/)
└── ~/.copilot/ + <VSCode>/User/mcp.json  # GitHub Copilot CLI & VS Code (copilot-instructions.md, hooks/, skills/)

<your-project>/                           # Per-repo structure created by ai-init
├── AGENTS.md                             # Tracked project rules, architecture, Build/Test/Lint commands
├── DESIGN.md                             # Optional tracked UI design contract (created with ai-init --web)
├── GEMINI.md -> AGENTS.md                # Local link/copy (ignored via .git/info/exclude)
├── CLAUDE.md -> AGENTS.md                # Local link/copy (ignored via .git/info/exclude)
└── .agents/{rules,skills,agents}         # Optional repo-specific rules/skills/subagents
```

---

## 4. How Skills Work: Token Cost & Dependency Graph

Skills use the YAML frontmatter field `disable-model-invocation` (`dmi`):

* **`disable-model-invocation: true`**: **Slash-command-only**. Consumes **0 tokens** in the system prompt until explicitly invoked.
* **`disable-model-invocation: false`**: Name and description are loaded into the session skill catalog so the model can trigger them proactively.

### Skill Dependency Graph (Do Not Break During Cleanup)
```text
/grill-me                      ──▶ grilling
/grill-with-docs               ──▶ grilling + domain-modeling
/improve-codebase-architecture ──▶ codebase-design + domain-modeling + grilling
/implement                     ──▶ tdd + code-review
/implement-spec                ──▶ setup-matt-pocock-skills + to-spec + to-tickets
/chief-of-staff                ──▶ to-spec + to-tickets + implement-spec + retro
/wayfinder                     ──▶ grilling + prototype + research + setup-matt-pocock-skills
/triage / /loop-me             ──▶ grilling (+ setup-matt-pocock-skills)
/tdd / /setup-ts-deep-modules  ──▶ codebase-design
/ask-matt                      ──▶ router across all Matt Pocock workflow skills
```

---

## 5. Operational Commands

| Command | What it does | When to use |
| :--- | :--- | :--- |
| `./install.sh` / `.\install.ps1` | Installs configs, hooks, shims, MCP, RTK, and skills for detected harnesses (add `--with-optional` or `--with-web` as needed). | Initial setup or after `git pull` (`--links-only` for instant local sync). |
| `./install.sh --doctor` | Verifies links/shims, JSON/TOML configs, `ai-guard --self-test`, `RTK`, MCP binaries, and `agy models`. | After installation, updates, or OS/harness upgrades. |
| `ai-init [--web]` | Copies `AGENTS.md.template` (+ `DESIGN.md.template` with `--web`), creates git-excluded `GEMINI.md` and `CLAUDE.md` aliases, and scaffolds `.agents/`. | **Once** in the root of every new or existing repository. |
| `ai-check` | Runs `gitleaks` (if installed) + Lint/Typecheck/Build/Test from `AGENTS.md` or auto-detected toolchain, logging to OS temp dir. | After edits or before requesting AI code review. |
| `ai-guard` | Universal `PreToolUse` guardrail blocking `.env`/SSH/key leaks (`deny`) and gating destructive POSIX/Windows commands (`force_ask`/`ask`). | Automatic via harness `PreToolUse` hooks and OpenCode/Pi plugins. |
| `ai-review [ref] [--harness h]` | Runs `ai-check` first, includes untracked files and `docs/SPEC.md`, and executes a single-pass review on `agy`, `claude`, `codex`, `opencode`, `pi`, `cursor-agent`, or `copilot`. | Before pushing or merging a feature. |
| `ai-worktree <name>` | Creates `feat/<name>` in `../<repo>-<name>` and runs `ai-init`. | Parallel features/experiments without dirtying the main working tree. |
| `rtk gain` | Shows intercepted commands and token savings across shells. | Verify RTK is active and track token savings. |

---

## 6. Context-Specific Workflow Prompts

### 1. Onboarding a New Repository (Any OS & Harness)
1. Run `ai-init` in the repository root.
2. Fill in real **Build**, **Test**, and **Lint** commands in `AGENTS.md` (use cross-platform commands such as `pytest`, `cargo test`, `npm test`, or `cmake --build build`).
3. Open your preferred harness (`agy`, `claude`, `codex`, `opencode`, `pi`, Cursor, or VS Code).

### 2. Starting From a Spec / PDF Assignment
1. Place the spec in `docs/spec.pdf` and run `ai-init`.
2. **Analysis & Spec**:
   > *"Index `docs/spec.pdf` with `ctx_index`, populate `AGENTS.md` with the stack and build/test commands, then run `/grill-with-docs` to resolve all edge cases before generating `docs/SPEC.md` with `/to-spec`."*
3. **Tickets & TDD**:
   > *"Split `docs/SPEC.md` with `/to-tickets`. Implement **Ticket 1** following `/tdd` and `ponytail`, delegating build and tests to `test-runner`."*

### 3. Cross-Harness Adversarial Review
Build in one harness/model family and review in another:
```bash
# Example: implement in Codex or OpenCode, then run a gated review with Claude Code or Antigravity
ai-review main --harness claude --spec docs/SPEC.md
ai-review main --harness antigravity --model claude-opus-5-5-high
```

### 4. Large-Codebase Study & Project Code Defense (Optional Skill `--with-optional`)
> *"Activate `/code-tutor` in **Map** mode on this repository: build a Macro/Meso mental model with a Mermaid diagram, propose a study order, and save the dependency index in `.agents/study/index.md`."*

### 5. Distinctive Web & Frontend Applications (Optional Profile `--with-web`)
1. Install the web profile once (`./install.sh --with-web` or `.\install.ps1 --with-web`) and initialize the repo with `ai-init --web`.
2. Lock the domain's visual identity in `DESIGN.md` before writing components:
   > *"Use `impeccable` to shape and document a distinctive visual direction in `DESIGN.md` tailored to this app's domain and audience (typography pair, surface/accent tokens, density, and forbidden anti-patterns). Implement the views, then open the running app via Playwright MCP on desktop and mobile viewports to critique and polish hierarchy, states, and accessibility."*

---

## 7. Troubleshooting & Platform Notes

### A. Windows Notes
* **Reopen terminal after first install**: `install.ps1` adds `%USERPROFILE%\.local\bin` to your Windows User `PATH` (`HKCU\Environment\Path`). Open a new PowerShell/CMD tab once so `ai-init`, `ai-check`, `ai-review`, and `ai-worktree` resolve globally.
* **No Developer Mode / Admin required**: If Windows blocks `os.symlink` (`WinError 1314`), `install.py` automatically uses NTFS junctions (directories), hardlinks (same-volume files), or synced copies (cross-drive). Re-run `.\install.ps1 --links-only` after `git pull` if using cross-drive copies.
* **Installing RTK on Windows**: `install.ps1` runs `winget install -e --id rtk-ai.rtk`. If compiling via Cargo, always run `cargo install --git https://github.com/rtk-ai/rtk --branch master rtk` (never `cargo install rtk`).

### B. Linux & Antigravity Notes
* **Antigravity Linux Terminal Sandbox (`exit 127` on `rtk`)**: Antigravity's Linux sandbox hides `$HOME` while `PreToolUse` hooks run on the host. Copy `rtk` to `/usr/local/bin/rtk` (`sudo install -m 755 "$(command -v rtk)" /usr/local/bin/rtk`).
* **Google AI Pro Quota Routing (Antigravity)**: Pair `Orchestrator (Neon)` + `Gemini 4 Hydrogen` for daily coding, `code-auditor` (`gemini-4-neon-high`) for static audits, and `ai-review --harness antigravity` (`claude-opus-5-5-high`) on the separate Claude/GPT quota pool.
* **Personal local overrides**: In Antigravity, create an untracked `~/.gemini/config/rules/local.md` (with `trigger: always_on` frontmatter). In Claude Code, Codex, OpenCode, Pi, or Copilot, write personal notes outside the `<!-- zero-g-harness:start --> ... <!-- zero-g-harness:end -->` markers — `install.py` preserves everything outside those markers!

---

## 8. Maintenance & Updates

```bash
# Linux / macOS / Git Bash
./install.sh --update && ./install.sh --doctor

# Windows PowerShell
.\install.ps1 --update; .\install.ps1 --doctor
```

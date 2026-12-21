# STRUCTURE.md — Multi-Harness & Cross-Platform Technical Map

> **Supported Platforms:** Linux, Windows 10/11 (PowerShell, CMD, Git Bash), macOS  
> **Supported Harnesses:** Google Antigravity (`antigravity`), Claude Code (`claude`), OpenAI Codex (`codex`), OpenCode (`opencode`), Pi (`pi`), Cursor (`cursor`), GitHub Copilot (`copilot`)  
> **Core Engine:** Zero-dependency Python 3 stdlib (`install.py` + `bin/ai-*`) + thin TypeScript in-process hook bridges (`config/plugins/*.ts`)

This document records the architecture, cross-platform link/shim mechanics, `PreToolUse` wire contracts, MCP mappings, subagent translation rules, and skill dependency graph of **`zero-g-harness`**.

---

## 1. Core Components

| Component | Source / Location | Role |
| :--- | :--- | :--- |
| **`install.py`** (+ `install.sh`, `install.ps1`) | Repo root | Cross-platform installer, config/hook/MCP merger, subagent transpiler, uninstaller, and `--doctor` health check. |
| **`bin/ai-guard`** | `~/.local/bin/ai-guard` (`.py`/`.cmd` on Win) | Single-source-of-truth `PreToolUse` security engine (POSIX + Windows PowerShell/CMD + multi-harness wire encoders + `--self-test`). |
| **`config/plugins/opencode-ai-guard.ts`** | `~/.config/opencode/plugins/ai-guard.ts` | OpenCode v1/v2 `execute.before` plugin delegating policy decisions to `ai-guard`. |
| **`config/plugins/pi-ai-guard.ts`** | `~/.pi/agent/extensions/ai-guard.ts` | Pi / Oh My Pi `tool_call` extension delegating policy decisions to `ai-guard` (with interactive `ctx.ui.confirm` support). |
| **`bin/ai-init`** | `~/.local/bin/ai-init` (`.py`/`.cmd` on Win) | Scaffolds `AGENTS.md` (+ `DESIGN.md` with `--web`), git-excluded `GEMINI.md` & `CLAUDE.md` aliases, and `.agents/{rules,skills,agents}`. |
| **`bin/ai-check`** | `~/.local/bin/ai-check` (`.py`/`.cmd` on Win) | Runs `gitleaks` (including inside worktrees) + `AGENTS.md` or auto-detected Cargo/Go/Node/Python/CMake gates. |
| **`bin/ai-review`** | `~/.local/bin/ai-review` (`.py`/`.cmd` on Win) | Runs `ai-check`, then executes single-pass fresh-eyes review via `agy`, `claude`, `codex`, `opencode`, `pi`, `cursor-agent`, or `copilot`. |
| **`bin/ai-worktree`** | `~/.local/bin/ai-worktree` (`.py`/`.cmd` on Win) | Creates isolated `feat/<name>` worktree in `../<repo>-<name>` and runs `ai-init` (supports `--web`). |
| **RTK (Rust Token Killer)** | Upstream (`curl\|sh` or `winget`) | Transparent shell output compression across all 7 harnesses. |
| **Context Mode + Repomix + Context7** | Upstream (`npm` + remote HTTP) | Local SQLite FTS5 indexing, Tree-sitter `--compress` repo packing, and live library documentation. |
| **Impeccable + Playwright MCP (`--with-web`)** | Opt-in upstream (`npx skills` + `@playwright/mcp`) | Domain-specific frontend design direction, anti-slop critique/polish, and live browser inspection across active harnesses. |

---

## 2. Cross-Platform Filesystem & Link Mechanics

### 2.1 Link Fallback Ladder (`link_item` in `install.py`)
1. **Native Symlink (`os.symlink`)**: Default on Linux, macOS, and Windows with Developer Mode.
2. **NTFS Directory Junction (`mklink /J`) / File Hardlink (`os.link`)**: Automatic non-admin fallback on Windows when `WinError 1314` occurs on same-volume paths.
3. **Synced Copy (`shutil.copy2` / `shutil.copytree`)**: Cross-drive Windows fallback (`EXDEV`), verified by `--doctor` via byte-for-byte comparison.

### 2.2 Windows CLI Shims & Stdio MCP Wrapping
- On Windows, `install.py` installs `ai-<name>.py`, `ai-<name>` (for Git Bash), and `ai-<name>.cmd` (for PowerShell/CMD, trying `py -3` then `python`) into `%USERPROFILE%\.local\bin`, and registers that directory in `HKCU\Environment\Path`.
- Because `npm i -g` creates `.cmd` wrappers on Windows (`repomix.cmd`, `context-mode.cmd`), stdio MCP entries generated on Windows use `"command": "cmd", "args": ["/c", "<tool>", ...]` so `CreateProcess` never fails with `ENOENT`.

---

## 3. Multi-Harness Configuration Map

| Harness | Global Instructions | `PreToolUse` Hook / Plugin | MCP Config File & Schema | Subagents |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity** | `~/.gemini/config/GEMINI.md` (linked) | `~/.gemini/config/hooks.json` | `~/.gemini/config/mcp_config.json` (`mcpServers` + `serverUrl`) | `~/.gemini/config/agents/*.md` |
| **Claude Code** | `~/.claude/CLAUDE.md` (managed block) | `~/.claude/settings.json` (`hooks.PreToolUse`) | `~/.claude.json` (`mcpServers`, `"type": "http"`) + `context-mode` plugin | `~/.claude/agents/*.md` |
| **Codex** | `~/.codex/AGENTS.md` (managed block) | `~/.codex/hooks.json` (`hooks.PreToolUse`) | `~/.codex/config.toml` (`[mcp_servers.<id>]`) | `~/.codex/skills/` |
| **OpenCode** | `~/.config/opencode/AGENTS.md` (managed block) | `~/.config/opencode/plugins/ai-guard.ts` | `~/.config/opencode/opencode.json[c]` (`mcp`, `"type": "remote"\|"local"`) | `~/.config/opencode/agents/*.md` |
| **Pi** | `~/.pi/agent/AGENTS.md` (managed block) | `~/.pi/agent/extensions/ai-guard.ts` | In-process `context-mode` package | `~/.pi/agent/skills/` |
| **Cursor** | `~/.cursor/rules/zero-g-global.mdc` | `~/.cursor/hooks.json` (`hooks.preToolUse`) | `~/.cursor/mcp.json` (`mcpServers`) | `~/.cursor/agents/*.md` |
| **Copilot** | `~/.copilot/copilot-instructions.md` (managed block) | `~/.copilot/hooks/zero-g-guard{,-vscode}.json` | `<VSCode>/User/mcp.json` (`servers`) + `context-mode` | `~/.copilot/skills/` |

> **Why managed blocks (`<!-- zero-g-harness:start -->`)?**  
> `rtk init -g` mutates `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, and `~/.copilot/copilot-instructions.md` to append `@RTK.md`. Using delimited managed blocks instead of symlinks to `config/GEMINI.md` lets `RTK` imports, personal overrides, and `zero-g-harness` rules coexist cleanly without dirtying `git status` in this repository.

---

## 4. `ai-guard` Universal `PreToolUse` Wire Contracts

`bin/ai-guard` normalizes tool names and arguments across POSIX & Windows shells (`bash`, `sh`, `powershell`, `pwsh`, `cmd`), file tools (`read_file`, `Read`, `view`, `Write`, `Edit`, `MultiEdit`, etc.), patch tools (`apply_patch`), and MCP/URL tools (`call_mcp_tool`, `mcp__*`, `ctx_execute`/`ctx_batch`, `pack_codebase`, `playwright`, `read_url_content`), then encodes decisions into each harness's native protocol:

| Target (`--agent`) | Input Shape (`stdin`) | `allow` Output | `deny` / `ask` Output |
| :--- | :--- | :--- | :--- |
| `antigravity` / `json` | `{"toolCall": {"name", "args"}}` or `{"tool", "input"}` | `{"decision": "allow"}` | `{"decision": "deny"\|"force_ask"\|"ask", "reason": "..."}` |
| `claude` / `codex` / `vscode` | `{"hook_event_name": "PreToolUse", "tool_name", "tool_input"}` | Empty `stdout`, exit `0` | `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny"\|"ask", "permissionDecisionReason": "..."}}` |
| `copilot-cli` | `{"toolName", "toolArgs"}` | Empty `stdout`, exit `0` | `{"permissionDecision": "deny"\|"ask", "permissionDecisionReason": "..."}` |
| `cursor` | `{"tool_name", "tool_input"}` | `{"permission": "allow"}` | `{"permission": "deny"\|"ask", "user_message": "...", "agent_message": "..."}` |
| OpenCode / Pi TS bridges | Calls `ai-guard --agent json` | No-op / `undefined` | OpenCode throws `Error(reason)`; Pi returns `{ block: true, reason }` (or prompts via `ctx.ui.confirm`) |

---

## 5. Subagent Matrix (`config/agents/*.md`)

| Subagent | Role | Antigravity (`model` / `tools`) | Claude Code (`model` / `tools`) | OpenCode (`permission:`) | Cursor (`readonly`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `codebase-explorer` | Fast read-only reconnaissance (`file:line`, deps) | `gemini-4-hydrogen-low` (`view_file`, `grep_search`, `find_by_name`) | `haiku` (`Read, Grep, Glob`; denies `Edit, Write, Bash`) | Denies `edit`, `bash` | `true` |
| `code-implementer` | Scoped file edits without shell execution | `gemini-4-hydrogen-high` (+ `write_to_file`, `replace_file_content`) | `sonnet` (`Read, Grep, Glob, Edit, Write`; denies `Bash`) | Denies `bash` | `false` |
| `test-runner` | RTK-filtered builds, linters, and test suites | `gemini-4-hydrogen-low` (`view_file`, `grep_search`, `run_command`) | `haiku` (`Read, Grep, Glob, Bash`; denies `Edit, Write`) | Denies `edit` | `false` |
| `code-auditor` | Independent fresh-eyes static audit | `gemini-4-neon-high` (`view_file`, `grep_search`, `find_by_name`) | `opus` (`Read, Grep, Glob`; denies `Edit, Write, Bash`) | Denies `edit`, `bash` | `true` |

---

## 6. Skills Architecture & Dependency Graph

- **`disable-model-invocation: true`**: Slash-command-only (**0 tokens** in base system prompt).
- **`disable-model-invocation: false`**: Loaded into session skill catalog for proactive invocation.
- Installed globally to all active harnesses via `npx skills add ... -g -y -a <agent-slugs>`.

```text
grill-me                      ──▶ grilling
grill-with-docs               ──▶ grilling, domain-modeling
improve-codebase-architecture ──▶ codebase-design, domain-modeling, grilling
implement                     ──▶ tdd, code-review
implement-spec                ──▶ setup-matt-pocock-skills, to-spec, to-tickets
chief-of-staff                ──▶ to-spec, to-tickets, implement-spec, retro
wayfinder                     ──▶ grilling, prototype, research, setup-matt-pocock-skills
triage / loop-me              ──▶ grilling (+ setup-matt-pocock-skills)
tdd / setup-ts-deep-modules   ──▶ codebase-design
to-spec / to-tickets / code-review ──▶ setup-matt-pocock-skills
ask-matt                      ──▶ router over all Matt Pocock workflow skills
```

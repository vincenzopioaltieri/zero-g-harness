#!/usr/bin/env python3
"""Cross-platform, multi-harness installer and doctor for zero-g-harness.

Supports Linux, macOS, and Windows (PowerShell, CMD, Git Bash) across:
  - antigravity (Google Antigravity VS Code + agy CLI)
  - claude      (Anthropic Claude Code)
  - codex       (OpenAI Codex CLI & IDE extension)
  - opencode    (OpenCode CLI & Desktop)
  - pi          (Pi Coding Agent / Oh My Pi)
  - cursor      (Cursor IDE & cursor-agent CLI)
  - copilot     (GitHub Copilot CLI & VS Code Copilot)
"""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys

ALL_HARNESSES = ("antigravity", "claude", "codex", "opencode", "pi", "cursor", "copilot")
HARNESS_ALIASES = {
    "agy": "antigravity",
    "antigravity": "antigravity",
    "claude": "claude",
    "claude-code": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "pi": "pi",
    "omp": "pi",
    "cursor": "cursor",
    "copilot": "copilot",
    "copilot-cli": "copilot",
    "github-copilot": "copilot",
    "vscode": "copilot",
}
SKILLS_AGENT_SLUGS = {
    "antigravity": "antigravity",
    "claude": "claude-code",
    "codex": "codex",
    "opencode": "opencode",
    "pi": "pi",
    "cursor": "cursor",
    "copilot": "github-copilot",
}
MD_START = "<!-- zero-g-harness:start -->"
MD_END = "<!-- zero-g-harness:end -->"
TOML_START = "# zero-g-harness:mcp:start"
TOML_END = "# zero-g-harness:mcp:end"
PLAYWRIGHT_MCP_ARGS = ["-y", "@playwright/mcp@latest", "--no-webmcp"]
LEGACY_PLAYWRIGHT_MCP_ARGS = ["-y", "@playwright/mcp@latest"]
IS_WIN = os.name == "nt"

ALLOWED_AGY_TOOLS = {
    "view_file", "grep_search", "find_by_name", "list_dir",
    "write_to_file", "replace_file_content", "multi_replace_file_content",
    "run_command", "search_web", "read_url_content",
}


def resolve_home() -> Path:
    override = os.environ.get("ZERO_G_HOME")
    if override:
        return Path(override).expanduser().resolve()
    if IS_WIN:
        up = os.environ.get("USERPROFILE")
        if up:
            return Path(up).resolve()
    else:
        h = os.environ.get("HOME")
        if h:
            return Path(h).resolve()
    return Path.home().resolve()


class HarnessPaths:
    def __init__(self, home: Path) -> None:
        self.home = home
        self.bin_dir = home / ".local" / "bin"
        self.shared_dir = home / ".zero-g-harness"
        self.ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.backup_dir = self.shared_dir / "backups" / self.ts

        sandboxed = bool(os.environ.get("ZERO_G_HOME"))
        self.agy_cfg = home / ".gemini" / "config"
        self.claude_dir = Path(os.environ["CLAUDE_CONFIG_DIR"]).resolve() if (not sandboxed and os.environ.get("CLAUDE_CONFIG_DIR")) else (home / ".claude")
        self.claude_json = home / ".claude.json"
        self.codex_dir = Path(os.environ["CODEX_HOME"]).resolve() if (not sandboxed and os.environ.get("CODEX_HOME")) else (home / ".codex")
        self.cursor_dir = home / ".cursor"
        self.copilot_dir = Path(os.environ["COPILOT_HOME"]).resolve() if (not sandboxed and os.environ.get("COPILOT_HOME")) else (home / ".copilot")

        if not sandboxed and os.environ.get("OPENCODE_CONFIG_DIR"):
            self.opencode_dir = Path(os.environ["OPENCODE_CONFIG_DIR"]).resolve()
        elif not sandboxed and os.environ.get("XDG_CONFIG_HOME"):
            self.opencode_dir = Path(os.environ["XDG_CONFIG_HOME"]).resolve() / "opencode"
        elif not sandboxed and IS_WIN and os.environ.get("APPDATA") and (Path(os.environ["APPDATA"]) / "opencode").is_dir() and not (home / ".config" / "opencode").is_dir():
            self.opencode_dir = Path(os.environ["APPDATA"]).resolve() / "opencode"
        else:
            self.opencode_dir = home / ".config" / "opencode"

        if not sandboxed and os.environ.get("PI_CODING_AGENT_DIR"):
            self.pi_agent_dir = Path(os.environ["PI_CODING_AGENT_DIR"]).resolve()
        else:
            self.pi_agent_dir = home / ".pi" / "agent"

        if IS_WIN and not sandboxed:
            appdata = Path(os.environ.get("APPDATA") or (home / "AppData" / "Roaming"))
            self.vscode_user_dir = appdata / "Code" / "User"
        elif sys.platform == "darwin" and not sandboxed:
            self.vscode_user_dir = home / "Library" / "Application Support" / "Code" / "User"
        else:
            xdg = Path(os.environ["XDG_CONFIG_HOME"]) if (os.environ.get("XDG_CONFIG_HOME") and not sandboxed) else (home / ".config")
            self.vscode_user_dir = xdg / "Code" / "User"

    def opencode_config_file(self) -> Path:
        json_p = self.opencode_dir / "opencode.json"
        jsonc_p = self.opencode_dir / "opencode.jsonc"
        if not json_p.is_file() and jsonc_p.is_file():
            return jsonc_p
        return json_p


def detect_installed_harnesses(paths: HarnessPaths) -> list[str]:
    found: list[str] = []
    checks = [
        ("antigravity", lambda: bool(shutil.which("agy")) or paths.agy_cfg.is_dir() or (paths.home / ".gemini" / "antigravity").is_dir()),
        ("claude", lambda: bool(shutil.which("claude")) or paths.claude_dir.is_dir()),
        ("codex", lambda: bool(shutil.which("codex")) or paths.codex_dir.is_dir()),
        ("opencode", lambda: bool(shutil.which("opencode")) or paths.opencode_dir.is_dir()),
        ("pi", lambda: bool(shutil.which("pi")) or paths.pi_agent_dir.is_dir() or (paths.home / ".pi").is_dir()),
        ("cursor", lambda: bool(shutil.which("cursor") or shutil.which("cursor-agent")) or paths.cursor_dir.is_dir()),
        ("copilot", lambda: bool(shutil.which("copilot")) or paths.copilot_dir.is_dir()),
    ]
    for name, fn in checks:
        if fn():
            found.append(name)
    return found or ["antigravity"]


def parse_harnesses(spec: str, paths: HarnessPaths) -> list[str]:
    raw = spec.strip().lower()
    if raw == "auto":
        return detect_installed_harnesses(paths)
    if raw in ("all", "*"):
        return list(ALL_HARNESSES)
    selected: list[str] = []
    for part in raw.split(","):
        tok = part.strip()
        if not tok:
            continue
        canon = HARNESS_ALIASES.get(tok)
        if not canon:
            print(f"[ERR] Unknown agent/harness '{tok}'. Valid: auto, all, {', '.join(ALL_HARNESSES)}", file=sys.stderr)
            sys.exit(1)
        if canon not in selected:
            selected.append(canon)
    return selected or detect_installed_harnesses(paths)


def _backup_rel_path(dst: Path, paths: HarnessPaths) -> Path:
    try:
        return dst.resolve().relative_to(paths.home)
    except ValueError:
        parent_hash = hashlib.sha256(str(dst.parent.resolve()).encode("utf-8")).hexdigest()[:12]
        return Path("_external") / parent_hash / dst.name


def backup_existing(dst: Path, paths: HarnessPaths) -> None:
    if not dst.exists() and not dst.is_symlink():
        return
    bak_dst = paths.backup_dir / _backup_rel_path(dst, paths)
    bak_dst.parent.mkdir(parents=True, exist_ok=True)
    if bak_dst.exists() or bak_dst.is_symlink():
        remove_path(bak_dst)
    shutil.move(str(dst), str(bak_dst))
    print(f"[BACKUP] {dst} -> {bak_dst}")


def is_linked_to(dst: Path, src: Path) -> bool:
    if dst.is_symlink():
        try:
            return dst.resolve() == src.resolve()
        except OSError:
            return False
    if dst.exists() and src.exists():
        try:
            return os.path.samefile(dst, src)
        except OSError:
            return False
    return False


def remove_path(p: Path) -> None:
    if p.is_symlink() or p.is_file():
        p.unlink()
    elif _is_windows_junction(p):
        os.rmdir(p)
    elif p.is_dir():
        shutil.rmtree(p)


def link_item(src: Path, dst: Path, paths: HarnessPaths) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if is_linked_to(dst, src):
        print(f"[LINK] {dst} -> {src} (ok)")
        return

    if dst.is_symlink():
        dst.unlink()
    elif _is_windows_junction(dst):
        os.rmdir(dst)
    elif dst.exists():
        if src.is_file() and dst.is_file() and src.read_bytes() == dst.read_bytes():
            dst.unlink()
        else:
            backup_existing(dst, paths)

    try:
        os.symlink(src, dst, target_is_directory=src.is_dir())
        print(f"[LINK] {dst} -> {src}")
        return
    except OSError:
        pass

    # Windows non-admin fallback (no Developer Mode required): Junction for dirs, Hardlink for files, else Copy
    if IS_WIN and src.is_dir():
        try:
            proc = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(dst), str(src)],
                capture_output=True,
                text=True,
            )
            if proc.returncode == 0:
                print(f"[JUNCTION] {dst} -> {src}")
                return
        except OSError:
            pass
    elif src.is_file():
        try:
            os.link(src, dst)
            print(f"[HARDLINK] {dst} -> {src}")
            return
        except OSError:
            pass

    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)
    print(f"[COPY] {dst} <- {src} (symlink fallback)")


def _is_windows_junction(dst: Path) -> bool:
    if not IS_WIN or dst.is_symlink():
        return False
    is_junc = getattr(os.path, "isjunction", None)
    if callable(is_junc):
        return bool(is_junc(dst))
    try:
        attrs = getattr(dst.lstat(), "st_file_attributes", 0)
        return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    except OSError:
        return False


def unlink_to_copy(dst: Path) -> None:
    if dst.is_symlink():
        if not dst.exists():
            dst.unlink()
            print(f"[CLEAN] Removed dangling symlink {dst}")
            return
        target = dst.resolve()
        dst.unlink()
        if target.is_dir():
            shutil.copytree(target, dst)
        else:
            shutil.copy2(target, dst)
        print(f"[DETACH] {dst} is now a standalone copy")
    elif _is_windows_junction(dst):
        try:
            target = dst.resolve()
            os.rmdir(dst)
            if target.exists():
                shutil.copytree(target, dst)
                print(f"[DETACH] {dst} junction replaced with standalone directory")
        except OSError:
            pass
    elif dst.is_file():
        # Detach NTFS/POSIX hardlinks so edits after --uninstall never mutate the repo
        try:
            if dst.stat().st_nlink > 1:
                data = dst.read_bytes()
                dst.unlink()
                dst.write_bytes(data)
                print(f"[DETACH] {dst} hardlink replaced with standalone copy")
        except OSError:
            pass


def upsert_managed_markdown(dst: Path, body: str, paths: HarnessPaths) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    block = f"{MD_START}\n{body.strip()}\n{MD_END}\n"
    if dst.is_symlink():
        # Replace legacy symlink with regular managed file so RTK/user lines never dirty the git repo
        target_txt = dst.read_text(encoding="utf-8", errors="replace") if dst.exists() else ""
        dst.unlink()
        if target_txt.strip() and target_txt.strip() != body.strip():
            backup_existing_text(dst, target_txt, paths)
        dst.write_text(block, encoding="utf-8")
        print(f"[RULES] Wrote managed instructions to {dst}")
        return

    if not dst.is_file():
        dst.write_text(block, encoding="utf-8")
        print(f"[RULES] Created {dst}")
        return

    existing = dst.read_text(encoding="utf-8", errors="replace")
    pattern = re.compile(rf"{re.escape(MD_START)}.*?{re.escape(MD_END)}\n?", re.DOTALL)
    if pattern.search(existing):
        updated = pattern.sub(lambda _: block, existing, count=1)
    else:
        sep = "" if (not existing or existing.endswith("\n\n")) else ("\n" if existing.endswith("\n") else "\n\n")
        updated = existing + sep + block

    if updated != existing:
        dst.write_text(updated, encoding="utf-8")
        print(f"[RULES] Updated managed block in {dst}")
    else:
        print(f"[SKIP] {dst} already up to date")


def remove_managed_markdown(dst: Path) -> None:
    if not dst.is_file() or dst.is_symlink():
        return
    existing = dst.read_text(encoding="utf-8", errors="replace")
    pattern = re.compile(rf"\n?{re.escape(MD_START)}.*?{re.escape(MD_END)}\n?", re.DOTALL)
    updated = pattern.sub("\n", existing).strip()
    if updated != existing.strip():
        if updated:
            dst.write_text(updated + "\n", encoding="utf-8")
            print(f"[CLEAN] Removed zero-g-harness block from {dst}")
        else:
            dst.unlink()
            print(f"[CLEAN] Removed empty {dst}")


def backup_existing_text(dst: Path, content: str, paths: HarnessPaths) -> None:
    bak = paths.backup_dir / _backup_rel_path(dst, paths)
    # Preserve the original pre-install snapshot when apply_all_configs runs a second pass
    if bak.exists():
        return
    bak.parent.mkdir(parents=True, exist_ok=True)
    bak.write_text(content, encoding="utf-8")


def strip_jsonc(raw: str) -> str:
    """Strip // and /* */ comments and trailing commas outside JSON string literals."""
    out: list[str] = []
    in_str = False
    esc = False
    i, n = 0, len(raw)
    while i < n:
        ch = raw[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
        elif ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and raw[i + 1] == "/":
            i += 2
            while i < n and raw[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and raw[i + 1] == "*":
            i += 2
            while i + 1 < n and not (raw[i] == "*" and raw[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1

    # Second pass: drop trailing commas before } or ] outside strings
    pass1 = "".join(out)
    final: list[str] = []
    in_str = False
    esc = False
    i, n = 0, len(pass1)
    while i < n:
        ch = pass1[i]
        if in_str:
            final.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
        elif ch == '"':
            in_str = True
            final.append(ch)
            i += 1
        elif ch == ",":
            j = i + 1
            while j < n and pass1[j] in " \t\r\n":
                j += 1
            if j < n and pass1[j] in "}]":
                i += 1
                continue
            final.append(ch)
            i += 1
        else:
            final.append(ch)
            i += 1
    return "".join(final)


def load_json_lenient(path: Path) -> dict | None:
    if not path.is_file():
        return {}
    raw = path.read_text(encoding="utf-8", errors="replace").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        try:
            data = json.loads(strip_jsonc(raw))
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            return None


def write_json_file(path: Path, data: dict, paths: HarnessPaths) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(data, indent=2) + "\n"
    if path.is_symlink():
        old = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        path.unlink()
        if old and old != rendered:
            backup_existing_text(path, old, paths)
    elif path.is_file():
        old = path.read_text(encoding="utf-8", errors="replace")
        if old == rendered:
            return
        backup_existing_text(path, old, paths)
    path.write_text(rendered, encoding="utf-8")


def guard_command_for(paths: HarnessPaths, agent: str) -> str:
    if IS_WIN:
        # Single quoted path avoids cmd.exe /c multi-quote stripping and survives Python upgrades/venvs
        shim = paths.bin_dir / "ai-guard.cmd"
        return f'"{shim}" --agent {agent}'
    script = paths.bin_dir / "ai-guard"
    return f'python3 "{script}" --agent {agent}'


def stdio_mcp_cmd(binary: str, args: list[str]) -> tuple[str, list[str]]:
    if IS_WIN:
        return "cmd", ["/c", binary, *args]
    return binary, args


def _upsert_playwright_stdio(servers: dict) -> None:
    pw_cmd, pw_args = stdio_mcp_cmd("npx", PLAYWRIGHT_MCP_ARGS)
    _, legacy_args = stdio_mcp_cmd("npx", LEGACY_PLAYWRIGHT_MCP_ARGS)
    cur = servers.get("playwright")
    if cur is None or cur == {"command": pw_cmd, "args": legacy_args}:
        servers["playwright"] = {"command": pw_cmd, "args": pw_args}


def parse_repo_agent(md_path: Path) -> tuple[str, str, str]:
    """Return (name, description, body) from a repo config/agents/*.md file."""
    txt = md_path.read_text(encoding="utf-8")
    parts = txt.split("---", 2)
    if len(parts) < 3:
        return md_path.stem, "", txt.strip()
    fm, body = parts[1], parts[2].strip()
    name_m = re.search(r"^name:\s*(.+)$", fm, re.MULTILINE)
    desc_m = re.search(r"^description:\s*(.+)$", fm, re.MULTILINE)
    return (
        name_m.group(1).strip() if name_m else md_path.stem,
        desc_m.group(1).strip() if desc_m else "",
        body,
    )


def install_translated_agents(repo_dir: Path, harness: str, minimal: bool, paths: HarnessPaths) -> None:
    names = ("code-auditor.md", "test-runner.md") if minimal else tuple(
        sorted(p.name for p in (repo_dir / "config" / "agents").glob("*.md"))
    )
    claude_specs = {
        "code-auditor": ("Read, Grep, Glob", "Edit, Write, Bash", "opus"),
        "codebase-explorer": ("Read, Grep, Glob", "Edit, Write, Bash", "haiku"),
        "code-implementer": ("Read, Grep, Glob, Edit, Write", "Bash", "sonnet"),
        "test-runner": ("Read, Grep, Glob, Bash", "Edit, Write", "haiku"),
    }
    opencode_perms = {
        "code-auditor": [("edit", "deny"), ("bash", "deny")],
        "codebase-explorer": [("edit", "deny"), ("bash", "deny")],
        "code-implementer": [("bash", "deny")],
        "test-runner": [("edit", "deny")],
    }

    for fname in names:
        src = repo_dir / "config" / "agents" / fname
        if not src.is_file():
            continue
        name, desc, body = parse_repo_agent(src)

        if harness == "claude":
            tools, disallowed, model = claude_specs.get(name, ("Read, Grep, Glob", "Edit, Write", "sonnet"))
            out = (
                f"---\nname: {name}\ndescription: {desc}\n"
                f"tools: {tools}\ndisallowedTools: {disallowed}\nmodel: {model}\n---\n{body}\n"
            )
            dst = paths.claude_dir / "agents" / fname
        elif harness == "opencode":
            perms = opencode_perms.get(name, [])
            perm_lines = "\n".join(f"  {act}: {eff}" for act, eff in perms)
            perm_block = f"permission:\n{perm_lines}\n" if perm_lines else ""
            out = f"---\ndescription: {desc}\nmode: subagent\n{perm_block}---\n{body}\n"
            dst = paths.opencode_dir / "agents" / fname
        elif harness == "cursor":
            ro = "true" if name in ("code-auditor", "codebase-explorer") else "false"
            out = f"---\nname: {name}\ndescription: {desc}\nreadonly: {ro}\n---\n{body}\n"
            dst = paths.cursor_dir / "agents" / fname
        else:
            continue

        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.is_file() or dst.read_text(encoding="utf-8", errors="replace") != out:
            dst.write_text(out, encoding="utf-8")
            print(f"[AGENT] Installed {harness} subagent: {dst}")


def ensure_windows_user_path(bin_dir: Path) -> None:
    if not IS_WIN or os.environ.get("ZERO_G_HOME"):
        return
    try:
        import winreg  # type: ignore[import-not-found]

        target = str(bin_dir)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
            try:
                cur_val, reg_type = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                cur_val, reg_type = "", winreg.REG_EXPAND_SZ
            entries = [e.strip() for e in str(cur_val).split(";") if e.strip()]
            norm_entries = [os.path.normcase(os.path.normpath(os.path.expandvars(e))) for e in entries]
            if os.path.normcase(os.path.normpath(target)) not in norm_entries:
                entries.append(target)
                winreg.SetValueEx(key, "Path", 0, reg_type, ";".join(entries))
                print(f"[PATH] Added {target} to Windows User PATH (reopen terminal to pick up).")
    except OSError as exc:
        print(f"[WARN] Could not auto-add {bin_dir} to Windows User PATH: {exc}")


def install_cli_wrappers(repo_dir: Path, paths: HarnessPaths) -> None:
    paths.bin_dir.mkdir(parents=True, exist_ok=True)
    paths.shared_dir.mkdir(parents=True, exist_ok=True)
    for tpl_name in ("AGENTS.md.template", "DESIGN.md.template"):
        link_item(
            repo_dir / "config" / "templates" / tpl_name,
            paths.shared_dir / "templates" / tpl_name,
            paths,
        )

    for src in sorted((repo_dir / "bin").glob("ai-*")):
        if not src.is_file():
            continue
        try:
            src.chmod(src.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        except OSError:
            pass
        name = src.name
        link_item(src, paths.bin_dir / name, paths)
        if IS_WIN:
            link_item(src, paths.bin_dir / f"{name}.py", paths)
            cmd_shim = paths.bin_dir / f"{name}.cmd"
            shim_body = (
                "@echo off\n"
                "where py >nul 2>nul\n"
                "if not errorlevel 1 (\n"
                f'  py -3 "%~dp0{name}.py" %*\n'
                "  exit /b\n"
                ")\n"
                f'python "%~dp0{name}.py" %*\n'
                "exit /b\n"
            )
            if not cmd_shim.is_file() or cmd_shim.read_text(encoding="utf-8", errors="replace") != shim_body:
                cmd_shim.write_text(shim_body, encoding="utf-8")
                print(f"[SHIM] {cmd_shim}")

    ensure_windows_user_path(paths.bin_dir)


def migrate_stray_backups(base_dir: Path, subdirs: tuple[str, ...], paths: HarnessPaths) -> None:
    for sub in subdirs:
        d = base_dir / sub
        if not d.is_dir():
            continue
        for item in list(d.glob("*.bak")) + list(d.glob("*.bak.*")):
            if not item.exists() and not item.is_symlink():
                continue
            try:
                rel = item.relative_to(paths.home)
            except ValueError:
                rel = Path(sub) / item.name
            bak_dst = paths.backup_dir / "migrated" / rel
            bak_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(item), str(bak_dst))
            print(f"[CLEAN] Moved stray backup out of scanned dir: {item} -> {bak_dst}")


def upsert_nested_pretool_hook(
    file_path: Path,
    matcher: str,
    command: str,
    paths: HarnessPaths,
    event_key: str = "PreToolUse",
    flat_cursor: bool = False,
) -> None:
    data = load_json_lenient(file_path)
    if data is None:
        print(f"[WARN] Skipping hook merge into malformed JSON: {file_path}")
        return
    if flat_cursor:
        data.setdefault("version", 1)
    hooks_obj = data.setdefault("hooks", {})
    if not isinstance(hooks_obj, dict):
        return
    arr = hooks_obj.setdefault(event_key, [])
    if not isinstance(arr, list):
        return

    if flat_cursor:
        entry = {"matcher": matcher, "command": command, "timeout": 10 if IS_WIN else 5}
        arr[:] = [e for e in arr if not (isinstance(e, dict) and "ai-guard" in str(e.get("command", "")))]
        arr.insert(0, entry)
    else:
        entry = {
            "matcher": matcher,
            "hooks": [{"type": "command", "command": command, "timeout": 10 if IS_WIN else 5}],
        }
        cleaned = []
        for item in arr:
            if not isinstance(item, dict):
                cleaned.append(item)
                continue
            inner = item.get("hooks")
            if isinstance(inner, list):
                kept = [h for h in inner if not (isinstance(h, dict) and "ai-guard" in str(h.get("command", "")))]
                if kept:
                    new_item = dict(item)
                    new_item["hooks"] = kept
                    cleaned.append(new_item)
            elif "ai-guard" not in str(item.get("command", "")):
                cleaned.append(item)
        cleaned.insert(0, entry)
        hooks_obj[event_key] = cleaned

    write_json_file(file_path, data, paths)
    print(f"[HOOK] Configured ai-guard ({event_key}) in {file_path}")


def remove_guard_from_hook_json(file_path: Path) -> None:
    if not file_path.is_file():
        return
    data = load_json_lenient(file_path)
    if not isinstance(data, dict) or not isinstance(data.get("hooks"), dict):
        return
    changed = False
    hooks_obj = data["hooks"]
    for ev in ("PreToolUse", "preToolUse"):
        arr = hooks_obj.get(ev)
        if not isinstance(arr, list):
            continue
        new_arr = []
        for item in arr:
            if not isinstance(item, dict):
                new_arr.append(item)
                continue
            if "ai-guard" in str(item.get("command", "")):
                changed = True
                continue
            inner = item.get("hooks")
            if isinstance(inner, list):
                kept = [h for h in inner if not (isinstance(h, dict) and "ai-guard" in str(h.get("command", "")))]
                if len(kept) != len(inner):
                    changed = True
                if kept:
                    cp = dict(item)
                    cp["hooks"] = kept
                    new_arr.append(cp)
            else:
                new_arr.append(item)
        hooks_obj[ev] = new_arr
    if changed:
        if file_path.is_symlink():
            file_path.unlink()
        file_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"[CLEAN] Removed ai-guard hook from {file_path}")


def install_optional_rule_as_skill(repo_dir: Path, skills_root: Path, paths: HarnessPaths) -> None:
    rule_src = repo_dir / "config" / "optional" / "rules" / "cpp-embedded-gem5.md"
    if not rule_src.is_file():
        return
    raw = rule_src.read_text(encoding="utf-8")
    parts = raw.split("---", 2)
    body = parts[2].strip() if len(parts) >= 3 else raw.strip()
    skill_dir = skills_root / "cpp-embedded-gem5"
    skill_dir.mkdir(parents=True, exist_ok=True)
    skill_md = (
        "---\n"
        "name: cpp-embedded-gem5\n"
        "description: Rules for C, C++, bare-metal ARM Cortex-M3 firmware, RISC-V assembly, and gem5 architectural simulation projects.\n"
        "---\n\n"
        f"{body}\n"
    )
    dst = skill_dir / "SKILL.md"
    if not dst.is_file() or dst.read_text(encoding="utf-8", errors="replace") != skill_md:
        dst.write_text(skill_md, encoding="utf-8")
        print(f"[OPTIONAL] Installed cpp-embedded-gem5 skill at {dst}")


# --- Per-Harness Config Applicators ---

def configure_antigravity(
    repo_dir: Path, paths: HarnessPaths, minimal: bool, with_optional: bool, with_web: bool = False
) -> None:
    cfg = paths.agy_cfg
    for sub in ("agents", "rules", "skills", "templates"):
        (cfg / sub).mkdir(parents=True, exist_ok=True)
    migrate_stray_backups(cfg, ("skills", "rules", "agents", "plugins"), paths)

    link_item(repo_dir / "config" / "GEMINI.md", cfg / "GEMINI.md", paths)
    if IS_WIN:
        # On Windows, ~/.local/bin/ai-guard is not directly executable without python.exe
        hooks_data = {
            "zero-g-safety-guard": {
                "enabled": True,
                "PreToolUse": [
                    {
                        "matcher": "run_command|view_file|read_file|grep_search|write_to_file|write_file|replace_file_content|edit_file|multi_replace_file_content|read_url_content|call_mcp_tool|mcp_.*",
                        "hooks": [
                            {
                                "type": "command",
                                "command": guard_command_for(paths, "antigravity"),
                                "timeout": 10,
                            }
                        ],
                    }
                ],
            }
        }
        write_json_file(cfg / "hooks.json", hooks_data, paths)
    else:
        link_item(repo_dir / "config" / "hooks.json", cfg / "hooks.json", paths)

    for tpl_name in ("AGENTS.md.template", "DESIGN.md.template"):
        link_item(repo_dir / "config" / "templates" / tpl_name, cfg / "templates" / tpl_name, paths)

    agent_files = (
        [repo_dir / "config" / "agents" / "code-auditor.md", repo_dir / "config" / "agents" / "test-runner.md"]
        if minimal
        else sorted((repo_dir / "config" / "agents").glob("*.md"))
    )
    for f in agent_files:
        link_item(f, cfg / "agents" / f.name, paths)

    if with_optional:
        link_item(repo_dir / "config" / "optional" / "rules" / "cpp-embedded-gem5.md", cfg / "rules" / "cpp-embedded-gem5.md", paths)
        legacy = cfg / "skills" / "academic-tutor"
        if legacy.is_symlink() and not legacy.exists():
            legacy.unlink()
        link_item(repo_dir / "config" / "optional" / "skills" / "code-tutor", cfg / "skills" / "code-tutor", paths)

    # Merge into copied mcp_config.json (never symlinked) so user custom MCP servers are preserved
    dst_mcp = cfg / "mcp_config.json"
    mcp_data = load_json_lenient(dst_mcp)
    if not isinstance(mcp_data, dict):
        mcp_data = {}
    servers = mcp_data.setdefault("mcpServers", {})
    if isinstance(servers, dict):
        servers.setdefault("context7", {"serverUrl": "https://mcp.context7.com/mcp"})
        servers.setdefault("gemini-api-docs", {"serverUrl": "https://gemini-api-docs-mcp.dev"})
        if not minimal:
            cm_cmd, cm_args = stdio_mcp_cmd("context-mode", ["mcp", "--agent", "gemini"])
            rx_cmd, rx_args = stdio_mcp_cmd("repomix", ["--mcp"])
            servers.setdefault("context-mode", {"command": cm_cmd, "args": cm_args})
            servers.setdefault("repomix", {"command": rx_cmd, "args": rx_args})
        if with_web:
            _upsert_playwright_stdio(servers)
    before = dst_mcp.read_text(encoding="utf-8", errors="replace") if (dst_mcp.is_file() and not dst_mcp.is_symlink()) else None
    write_json_file(dst_mcp, mcp_data, paths)
    after = dst_mcp.read_text(encoding="utf-8", errors="replace")
    if before is None:
        print(f"[COPY] {dst_mcp}")
    elif before != after:
        print(f"[COPY] Updated {dst_mcp}")
    else:
        print(f"[SKIP] {dst_mcp} already up to date")


def configure_claude(
    repo_dir: Path, paths: HarnessPaths, minimal: bool, with_optional: bool, with_web: bool = False
) -> None:
    rules_body = (repo_dir / "config" / "GEMINI.md").read_text(encoding="utf-8")
    upsert_managed_markdown(paths.claude_dir / "CLAUDE.md", rules_body, paths)
    upsert_nested_pretool_hook(
        paths.claude_dir / "settings.json",
        "^(Bash|PowerShell|Read|Grep|Write|Edit|MultiEdit|NotebookEdit|mcp__.*)$",
        guard_command_for(paths, "claude"),
        paths,
    )
    install_translated_agents(repo_dir, "claude", minimal, paths)

    if with_optional:
        link_item(repo_dir / "config" / "optional" / "rules" / "cpp-embedded-gem5.md", paths.claude_dir / "rules" / "cpp-embedded-gem5.md", paths)
        link_item(repo_dir / "config" / "optional" / "skills" / "code-tutor", paths.claude_dir / "skills" / "code-tutor", paths)

    cjson = load_json_lenient(paths.claude_json)
    if isinstance(cjson, dict):
        servers = cjson.setdefault("mcpServers", {})
        if isinstance(servers, dict):
            servers.setdefault("context7", {"type": "http", "url": "https://mcp.context7.com/mcp"})
            if not minimal:
                rx_cmd, rx_args = stdio_mcp_cmd("repomix", ["--mcp"])
                servers.setdefault("repomix", {"command": rx_cmd, "args": rx_args})
            if with_web:
                _upsert_playwright_stdio(servers)
            write_json_file(paths.claude_json, cjson, paths)


def configure_codex(
    repo_dir: Path, paths: HarnessPaths, minimal: bool, with_optional: bool, with_web: bool = False
) -> None:
    rules_body = (repo_dir / "config" / "GEMINI.md").read_text(encoding="utf-8")
    upsert_managed_markdown(paths.codex_dir / "AGENTS.md", rules_body, paths)
    upsert_nested_pretool_hook(
        paths.codex_dir / "hooks.json",
        "^(Bash|PowerShell|apply_patch|mcp__.*)$",
        guard_command_for(paths, "codex"),
        paths,
    )

    if with_optional:
        install_optional_rule_as_skill(repo_dir, paths.codex_dir / "skills", paths)
        link_item(repo_dir / "config" / "optional" / "skills" / "code-tutor", paths.codex_dir / "skills" / "code-tutor", paths)

    toml_path = paths.codex_dir / "config.toml"
    toml_path.parent.mkdir(parents=True, exist_ok=True)
    existing = toml_path.read_text(encoding="utf-8", errors="replace") if toml_path.is_file() else ""
    pat = re.compile(rf"{re.escape(TOML_START)}.*?{re.escape(TOML_END)}\n?", re.DOTALL)
    outside = pat.sub("", existing)

    lines = [TOML_START]
    if "[mcp_servers.context7]" not in outside:
        lines.append('[mcp_servers.context7]\nurl = "https://mcp.context7.com/mcp"')
    if not minimal and "[mcp_servers.repomix]" not in outside:
        rx_cmd, rx_args = stdio_mcp_cmd("repomix", ["--mcp"])
        args_toml = ", ".join(json.dumps(a) for a in rx_args)
        lines.append(f"[mcp_servers.repomix]\ncommand = {json.dumps(rx_cmd)}\nargs = [{args_toml}]")
    if (with_web or "[mcp_servers.playwright]" in existing) and "[mcp_servers.playwright]" not in outside:
        pw_cmd, pw_args = stdio_mcp_cmd("npx", PLAYWRIGHT_MCP_ARGS)
        args_toml = ", ".join(json.dumps(a) for a in pw_args)
        lines.append(f"[mcp_servers.playwright]\ncommand = {json.dumps(pw_cmd)}\nargs = [{args_toml}]")
    lines.append(TOML_END)
    block = "\n".join(lines) + "\n" if len(lines) > 2 else ""

    if pat.search(existing):
        updated = pat.sub(lambda _: block, existing, count=1)
    elif block:
        sep = "" if (not existing or existing.endswith("\n\n")) else ("\n" if existing.endswith("\n") else "\n\n")
        updated = existing + sep + block
    else:
        updated = existing

    if updated != existing:
        if toml_path.is_symlink():
            toml_path.unlink()
        if existing:
            backup_existing_text(toml_path, existing, paths)
        toml_path.write_text(updated, encoding="utf-8")
        print(f"[MCP] Updated {toml_path}")


def configure_opencode(
    repo_dir: Path, paths: HarnessPaths, minimal: bool, with_optional: bool, with_web: bool = False
) -> None:
    rules_body = (repo_dir / "config" / "GEMINI.md").read_text(encoding="utf-8")
    upsert_managed_markdown(paths.opencode_dir / "AGENTS.md", rules_body, paths)
    link_item(
        repo_dir / "config" / "plugins" / "opencode-ai-guard.ts",
        paths.opencode_dir / "plugins" / "ai-guard.ts",
        paths,
    )
    install_translated_agents(repo_dir, "opencode", minimal, paths)

    if with_optional:
        install_optional_rule_as_skill(repo_dir, paths.opencode_dir / "skills", paths)
        link_item(repo_dir / "config" / "optional" / "skills" / "code-tutor", paths.opencode_dir / "skills" / "code-tutor", paths)

    oc_file = paths.opencode_config_file()
    data = load_json_lenient(oc_file)
    if isinstance(data, dict):
        changed = False
        if "$schema" not in data:
            data["$schema"] = "https://opencode.ai/config.json"
            changed = True
        mcp = data.setdefault("mcp", {})
        if isinstance(mcp, dict):
            target = mcp["servers"] if isinstance(mcp.get("servers"), dict) else mcp
            if "context7" not in target:
                target["context7"] = {"type": "remote", "url": "https://mcp.context7.com/mcp", "enabled": True}
                changed = True
            if not minimal and "repomix" not in target:
                rx_cmd, rx_args = stdio_mcp_cmd("repomix", ["--mcp"])
                target["repomix"] = {"type": "local", "command": [rx_cmd, *rx_args], "enabled": True}
                changed = True
            if with_web:
                pw_cmd, pw_args = stdio_mcp_cmd("npx", PLAYWRIGHT_MCP_ARGS)
                _, legacy_args = stdio_mcp_cmd("npx", LEGACY_PLAYWRIGHT_MCP_ARGS)
                cur_pw = target.get("playwright")
                if cur_pw is None or cur_pw == {"type": "local", "command": [pw_cmd, *legacy_args], "enabled": True}:
                    target["playwright"] = {"type": "local", "command": [pw_cmd, *pw_args], "enabled": True}
                    changed = True
            if changed or not oc_file.is_file():
                write_json_file(oc_file, data, paths)


def configure_pi(
    repo_dir: Path, paths: HarnessPaths, _minimal: bool, with_optional: bool, _with_web: bool = False
) -> None:
    rules_body = (repo_dir / "config" / "GEMINI.md").read_text(encoding="utf-8")
    upsert_managed_markdown(paths.pi_agent_dir / "AGENTS.md", rules_body, paths)
    link_item(
        repo_dir / "config" / "plugins" / "pi-ai-guard.ts",
        paths.pi_agent_dir / "extensions" / "ai-guard.ts",
        paths,
    )
    if with_optional:
        install_optional_rule_as_skill(repo_dir, paths.pi_agent_dir / "skills", paths)
        link_item(repo_dir / "config" / "optional" / "skills" / "code-tutor", paths.pi_agent_dir / "skills" / "code-tutor", paths)


def configure_cursor(
    repo_dir: Path, paths: HarnessPaths, minimal: bool, with_optional: bool, with_web: bool = False
) -> None:
    rules_body = (repo_dir / "config" / "GEMINI.md").read_text(encoding="utf-8").strip()
    mdc = (
        "---\n"
        "description: Global engineering, minimalism, context-efficiency, and safety rules (zero-g-harness)\n"
        "alwaysApply: true\n"
        "---\n\n"
        f"{rules_body}\n"
    )
    global_mdc = paths.cursor_dir / "rules" / "zero-g-global.mdc"
    global_mdc.parent.mkdir(parents=True, exist_ok=True)
    if not global_mdc.is_file() or global_mdc.read_text(encoding="utf-8", errors="replace") != mdc:
        global_mdc.write_text(mdc, encoding="utf-8")
        print(f"[RULES] Installed Cursor global rule: {global_mdc}")

    upsert_nested_pretool_hook(
        paths.cursor_dir / "hooks.json",
        "Shell|Bash|Read|Grep|Write|Edit|Delete|MCP:.*|mcp.*",
        guard_command_for(paths, "cursor"),
        paths,
        event_key="preToolUse",
        flat_cursor=True,
    )
    install_translated_agents(repo_dir, "cursor", minimal, paths)

    if with_optional:
        opt_src = repo_dir / "config" / "optional" / "rules" / "cpp-embedded-gem5.md"
        if opt_src.is_file():
            parts = opt_src.read_text(encoding="utf-8").split("---", 2)
            body = parts[2].strip() if len(parts) >= 3 else opt_src.read_text(encoding="utf-8").strip()
            cpp_mdc = (
                "---\n"
                "description: Rules for C, C++, bare-metal ARM Cortex-M3 firmware, RISC-V assembly, and gem5 simulation.\n"
                "globs: *.c,*.cc,*.cpp,*.h,*.hpp,*.s,*.S,CMakeLists.txt,Makefile\n"
                "alwaysApply: false\n"
                "---\n\n"
                f"{body}\n"
            )
            dst_opt = paths.cursor_dir / "rules" / "cpp-embedded-gem5.mdc"
            if not dst_opt.is_file() or dst_opt.read_text(encoding="utf-8", errors="replace") != cpp_mdc:
                dst_opt.write_text(cpp_mdc, encoding="utf-8")
                print(f"[OPTIONAL] Installed Cursor rule: {dst_opt}")
        link_item(repo_dir / "config" / "optional" / "skills" / "code-tutor", paths.cursor_dir / "skills" / "code-tutor", paths)

    cmcp = load_json_lenient(paths.cursor_dir / "mcp.json")
    if isinstance(cmcp, dict):
        servers = cmcp.setdefault("mcpServers", {})
        if isinstance(servers, dict):
            servers.setdefault("context7", {"url": "https://mcp.context7.com/mcp"})
            if not minimal:
                rx_cmd, rx_args = stdio_mcp_cmd("repomix", ["--mcp"])
                cm_cmd, cm_args = stdio_mcp_cmd("context-mode", ["mcp"])
                servers.setdefault("repomix", {"command": rx_cmd, "args": rx_args})
                servers.setdefault("context-mode", {"command": cm_cmd, "args": cm_args})
            if with_web:
                _upsert_playwright_stdio(servers)
            write_json_file(paths.cursor_dir / "mcp.json", cmcp, paths)


def configure_copilot(
    repo_dir: Path,
    paths: HarnessPaths,
    minimal: bool,
    with_optional: bool,
    with_web: bool = False,
    antigravity_active: bool = False,
) -> None:
    rules_body = (repo_dir / "config" / "GEMINI.md").read_text(encoding="utf-8")
    upsert_managed_markdown(paths.copilot_dir / "copilot-instructions.md", rules_body, paths)

    cli_hook = {
        "version": 1,
        "hooks": {
            "preToolUse": [
                {
                    "type": "command",
                    "command": guard_command_for(paths, "auto"),
                    "timeoutSec": 10 if IS_WIN else 5,
                }
            ]
        },
    }
    vs_hook = {
        "version": 1,
        "hooks": {
            "PreToolUse": [
                {
                    "type": "command",
                    "command": guard_command_for(paths, "auto"),
                    "timeout": 10 if IS_WIN else 5,
                }
            ]
        },
    }
    write_json_file(paths.copilot_dir / "hooks" / "zero-g-guard.json", cli_hook, paths)
    write_json_file(paths.copilot_dir / "hooks" / "zero-g-guard-vscode.json", vs_hook, paths)
    print(f"[HOOK] Configured Copilot CLI & VS Code guardrails in {paths.copilot_dir / 'hooks'}")

    if with_optional:
        install_optional_rule_as_skill(repo_dir, paths.copilot_dir / "skills", paths)
        link_item(repo_dir / "config" / "optional" / "skills" / "code-tutor", paths.copilot_dir / "skills" / "code-tutor", paths)

    vmcp_path = paths.vscode_user_dir / "mcp.json"
    vmcp = load_json_lenient(vmcp_path)
    if isinstance(vmcp, dict):
        servers = vmcp.setdefault("servers", {})
        if isinstance(servers, dict):
            servers.setdefault("context7", {"type": "http", "url": "https://mcp.context7.com/mcp"})
            # Avoid spawning duplicate stdio MCP processes inside VS Code when Antigravity already runs them
            if not minimal and not antigravity_active:
                rx_cmd, rx_args = stdio_mcp_cmd("repomix", ["--mcp"])
                servers.setdefault("repomix", {"command": rx_cmd, "args": rx_args})
            if with_web and not antigravity_active:
                _upsert_playwright_stdio(servers)
            write_json_file(vmcp_path, vmcp, paths)


def apply_all_configs(
    repo_dir: Path,
    harnesses: list[str],
    paths: HarnessPaths,
    minimal: bool,
    with_optional: bool,
    with_web: bool = False,
) -> None:
    agy_active = "antigravity" in harnesses
    dispatch = {
        "antigravity": configure_antigravity,
        "claude": configure_claude,
        "codex": configure_codex,
        "opencode": configure_opencode,
        "pi": configure_pi,
        "cursor": configure_cursor,
        "copilot": lambda r, p, m, o, w: configure_copilot(r, p, m, o, w, antigravity_active=agy_active),
    }
    for h in harnesses:
        print(f"--- Configuring harness: {h} ---")
        dispatch[h](repo_dir, paths, minimal, with_optional, with_web)


# --- Upstream Tooling ---

def _find_rtk_bin(paths: HarnessPaths) -> str | None:
    found = shutil.which("rtk")
    if found:
        return found
    candidates = [
        paths.bin_dir / ("rtk.exe" if IS_WIN else "rtk"),
        paths.home / ".cargo" / "bin" / ("rtk.exe" if IS_WIN else "rtk"),
    ]
    if IS_WIN and os.environ.get("LOCALAPPDATA"):
        candidates.append(Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "WinGet" / "Links" / "rtk.exe")
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def install_rtk_upstream(harnesses: list[str], paths: HarnessPaths, upgrade: bool = False) -> None:
    if upgrade or not _find_rtk_bin(paths):
        action = "Updating" if upgrade else "Installing"
        print(f"[INFO] {action} RTK (Rust Token Killer) from upstream...")
        if IS_WIN:
            if shutil.which("winget"):
                sub = "upgrade" if upgrade else "install"
                subprocess.run(
                    ["winget", sub, "-e", "--id", "rtk-ai.rtk", "--accept-source-agreements", "--accept-package-agreements"],
                    check=False,
                )
            elif shutil.which("cargo"):
                print(f"[INFO] winget not found; {action.lower()} RTK via cargo from github.com/rtk-ai/rtk...")
                subprocess.run(
                    ["cargo", "install", "--git", "https://github.com/rtk-ai/rtk", "--branch", "master", "rtk"],
                    check=False,
                )
            else:
                print(f"[WARN] Update/install RTK manually on Windows via: winget {'upgrade' if upgrade else 'install'} -e --id rtk-ai.rtk")
        else:
            subprocess.run(
                ["sh", "-c", "curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh | sh"],
                check=False,
            )

    rtk_bin = _find_rtk_bin(paths)
    if not rtk_bin:
        print("[WARN] RTK binary not visible on PATH yet; reopen your terminal and re-run installer to finish 'rtk init'.")
        return

    rtk_flags: dict[str, list[str]] = {
        "antigravity": ["init", "-g", "--agent", "antigravity"],
        "claude": ["init", "-g", "--agent", "claude", "--auto-patch"],
        "codex": ["init", "-g", "--codex", "--auto-patch"],
        "opencode": ["init", "-g", "--opencode", "--auto-patch"],
        "pi": ["init", "-g", "--agent", "pi", "--auto-patch"],
        "cursor": ["init", "-g", "--agent", "cursor", "--auto-patch"],
        "copilot": ["init", "-g", "--copilot", "--auto-patch"],
    }
    for h in harnesses:
        flags = rtk_flags.get(h)
        if flags:
            subprocess.run([rtk_bin, *flags], stdin=subprocess.DEVNULL, check=False)


def _install_web_skills(npx_bin: str | None, agent_args: list[str]) -> None:
    if not npx_bin:
        print("[WARN] npx not found. Install Node.js to add Impeccable frontend skill.")
        return
    print("[INFO] Installing Impeccable frontend design skill (--with-web)...")
    subprocess.run(
        [npx_bin, "--yes", "skills", "add", "pbakaus/impeccable", "--skill", "impeccable", "-g", "-y", *agent_args],
        stdin=subprocess.DEVNULL,
        check=False,
    )


def install_upstream_packages(
    harnesses: list[str], paths: HarnessPaths, minimal: bool, with_web: bool = False
) -> None:
    print("=== Installing upstream tools & skills (from official sources) ===")
    install_rtk_upstream(harnesses, paths)

    npx_bin = shutil.which("npx")
    npm_bin = shutil.which("npm")
    skill_agents = [SKILLS_AGENT_SLUGS[h] for h in harnesses if h in SKILLS_AGENT_SLUGS]
    agent_args = ["-a", *skill_agents] if skill_agents else []

    if minimal:
        if npx_bin:
            print("[INFO] Installing Ponytail skill (minimal profile)...")
            subprocess.run(
                [npx_bin, "--yes", "skills", "add", "https://github.com/dietrichgebert/ponytail", "--skill", "ponytail", "-g", "-y", *agent_args],
                stdin=subprocess.DEVNULL,
                check=False,
            )
            if with_web:
                _install_web_skills(npx_bin, agent_args)
        else:
            print("[WARN] npx not found. Install Node.js to add Ponytail skill.")
        return

    if not npm_bin:
        print("[WARN] npm not found. Install Node.js first, then re-run installer.")
    else:
        if not shutil.which("context-mode"):
            subprocess.run([npm_bin, "i", "-g", "context-mode"], check=False)
        if not shutil.which("repomix"):
            subprocess.run([npm_bin, "i", "-g", "repomix"], check=False)

        cm_bin = shutil.which("context-mode")
        if cm_bin:
            cm_targets: list[str] = []
            cm_map = {
                "claude": ["claude-code"],
                "codex": ["codex"],
                "opencode": ["opencode"],
                "pi": ["pi"],
                "copilot": ["copilot-cli", "vscode"],
            }
            for h in harnesses:
                for t in cm_map.get(h, []):
                    if t not in cm_targets:
                        cm_targets.append(t)
            if cm_targets:
                subprocess.run(
                    [cm_bin, "setup", "--yes", "--no-input", "--agents", ",".join(cm_targets)],
                    stdin=subprocess.DEVNULL,
                    check=False,
                )

    if "antigravity" in harnesses:
        agy_bin = shutil.which("agy")
        if agy_bin:
            if not (paths.agy_cfg / "plugins" / "gemini-skills").is_dir():
                subprocess.run([agy_bin, "plugin", "install", "https://github.com/google-gemini/gemini-skills"], check=False)
        else:
            print("[WARN] agy CLI not found on PATH; skipped gemini-skills plugin install.")

    if npx_bin:
        print("[INFO] Installing upstream skills (Ponytail + Matt Pocock)...")
        subprocess.run(
            [npx_bin, "--yes", "skills", "add", "https://github.com/dietrichgebert/ponytail", "--skill", "ponytail", "-g", "-y", *agent_args],
            stdin=subprocess.DEVNULL,
            check=False,
        )
        subprocess.run(
            [npx_bin, "--yes", "skills@latest", "add", "mattpocock/skills", "-g", "-y", *agent_args],
            stdin=subprocess.DEVNULL,
            check=False,
        )
        if with_web:
            _install_web_skills(npx_bin, agent_args)


# --- Uninstall & Update ---

def run_uninstall(repo_dir: Path, paths: HarnessPaths) -> int:
    for tpl_name in ("AGENTS.md.template", "DESIGN.md.template"):
        unlink_to_copy(paths.shared_dir / "templates" / tpl_name)
    unlink_to_copy(paths.agy_cfg / "GEMINI.md")
    agy_hooks = paths.agy_cfg / "hooks.json"
    if agy_hooks.is_symlink() or agy_hooks.is_file():
        hdata = load_json_lenient(agy_hooks)
        if isinstance(hdata, dict) and "zero-g-safety-guard" in hdata:
            del hdata["zero-g-safety-guard"]
            if agy_hooks.is_symlink():
                agy_hooks.unlink()
            if hdata:
                agy_hooks.write_text(json.dumps(hdata, indent=2) + "\n", encoding="utf-8")
                print(f"[CLEAN] Removed zero-g-safety-guard from {agy_hooks}")
            else:
                if agy_hooks.exists():
                    agy_hooks.unlink()
                print(f"[CLEAN] Removed {agy_hooks}")
        else:
            unlink_to_copy(agy_hooks)
    for tpl_name in ("AGENTS.md.template", "DESIGN.md.template"):
        unlink_to_copy(paths.agy_cfg / "templates" / tpl_name)
    unlink_to_copy(paths.agy_cfg / "rules" / "cpp-embedded-gem5.md")
    unlink_to_copy(paths.agy_cfg / "skills" / "code-tutor")
    for f in (repo_dir / "config" / "agents").glob("*.md"):
        unlink_to_copy(paths.agy_cfg / "agents" / f.name)

    for md_file in (
        paths.claude_dir / "CLAUDE.md",
        paths.codex_dir / "AGENTS.md",
        paths.opencode_dir / "AGENTS.md",
        paths.pi_agent_dir / "AGENTS.md",
        paths.copilot_dir / "copilot-instructions.md",
    ):
        remove_managed_markdown(md_file)

    for hj in (
        paths.claude_dir / "settings.json",
        paths.codex_dir / "hooks.json",
        paths.cursor_dir / "hooks.json",
    ):
        remove_guard_from_hook_json(hj)

    codex_toml = paths.codex_dir / "config.toml"
    if codex_toml.is_file() and not codex_toml.is_symlink():
        raw_toml = codex_toml.read_text(encoding="utf-8", errors="replace")
        cleaned_toml = re.sub(rf"\n?{re.escape(TOML_START)}.*?{re.escape(TOML_END)}\n?", "\n", raw_toml, flags=re.DOTALL).strip()
        if cleaned_toml != raw_toml.strip():
            if cleaned_toml:
                codex_toml.write_text(cleaned_toml + "\n", encoding="utf-8")
                print(f"[CLEAN] Removed managed MCP block from {codex_toml}")
            else:
                codex_toml.unlink()
                print(f"[CLEAN] Removed empty {codex_toml}")

    for extra in (
        paths.opencode_dir / "plugins" / "ai-guard.ts",
        paths.pi_agent_dir / "extensions" / "ai-guard.ts",
        paths.copilot_dir / "hooks" / "zero-g-guard.json",
        paths.copilot_dir / "hooks" / "zero-g-guard-vscode.json",
        paths.cursor_dir / "rules" / "zero-g-global.mdc",
        paths.cursor_dir / "rules" / "cpp-embedded-gem5.mdc",
    ):
        if extra.exists() or extra.is_symlink():
            remove_path(extra)
            print(f"[CLEAN] Removed {extra}")

    for opt_link in (
        paths.claude_dir / "rules" / "cpp-embedded-gem5.md",
        paths.claude_dir / "skills" / "code-tutor",
        paths.codex_dir / "skills" / "code-tutor",
        paths.opencode_dir / "skills" / "code-tutor",
        paths.pi_agent_dir / "skills" / "code-tutor",
        paths.cursor_dir / "skills" / "code-tutor",
        paths.copilot_dir / "skills" / "code-tutor",
    ):
        unlink_to_copy(opt_link)

    for src in (repo_dir / "bin").glob("ai-*"):
        unlink_to_copy(paths.bin_dir / src.name)
        if IS_WIN:
            unlink_to_copy(paths.bin_dir / f"{src.name}.py")

    print(f"[OK] Links detached and hooks cleaned. You can now safely move or delete {repo_dir}.")
    return 0


def _check_linux_sandbox_rtk_sync(paths: HarnessPaths, fallback_rtk: str | None) -> tuple[str, str]:
    """Return (status, message) comparing user RTK binary against /usr/local/bin/rtk."""
    sys_rtk = Path("/usr/local/bin/rtk")
    user_rtk = paths.bin_dir / "rtk"
    src_rtk = str(user_rtk) if user_rtk.is_file() else (fallback_rtk or "")
    if not (sys_rtk.is_file() and not sys_rtk.is_symlink() and os.access(sys_rtk, os.X_OK)):
        return (
            "warn",
            f"rtk missing in /usr/local/bin/rtk; Antigravity Linux Terminal Sandbox hides $HOME by default (exit 127). "
            f'Fix: sudo install -m 755 "{src_rtk}" /usr/local/bin/rtk',
        )
    if src_rtk and Path(src_rtk).is_file() and Path(src_rtk).resolve() != sys_rtk.resolve():
        u_ver = subprocess.run([src_rtk, "--version"], capture_output=True, text=True).stdout.strip()
        s_ver = subprocess.run([str(sys_rtk), "--version"], capture_output=True, text=True).stdout.strip()
        if u_ver and s_ver and u_ver != s_ver:
            return (
                "warn",
                f"RTK sandbox version drift: {src_rtk} ({u_ver}) != /usr/local/bin/rtk ({s_ver}). "
                f'Fix: sudo install -m 755 "{src_rtk}" /usr/local/bin/rtk',
            )
    return ("ok", "RTK binary visible and synced to Antigravity Terminal Sandbox: /usr/local/bin/rtk")


def run_update(
    repo_dir: Path,
    harnesses: list[str],
    paths: HarnessPaths,
    agents_spec: str = "auto",
    minimal: bool = False,
    with_optional: bool = False,
    with_web: bool = False,
) -> int:
    print("=== Updating upstream MCP servers, RTK & plugins ===")
    npm_bin = shutil.which("npm")
    if npm_bin:
        npm_pkgs = ["context-mode", "repomix"]
        if shutil.which("ast-grep") or shutil.which("sg"):
            npm_pkgs.append("@ast-grep/cli")
        subprocess.run([npm_bin, "update", "-g", *npm_pkgs], check=False)
    cm_bin = shutil.which("context-mode")
    if cm_bin:
        subprocess.run([cm_bin, "setup", "--repair", "--yes", "--no-input"], stdin=subprocess.DEVNULL, check=False)
    gskills = paths.agy_cfg / "plugins" / "gemini-skills"
    if (gskills / ".git").exists() and shutil.which("git"):
        subprocess.run(["git", "-C", str(gskills), "pull", "--ff-only"], check=False)
    npx_bin = shutil.which("npx")
    if npx_bin:
        subprocess.run([npx_bin, "--yes", "skills", "update", "-g", "-y"], stdin=subprocess.DEVNULL, check=False)

    install_rtk_upstream(harnesses, paths, upgrade=True)

    # Re-apply local configs, hooks & managed blocks after upstream setup/init patches
    if agents_spec.strip().lower() == "auto":
        harnesses = parse_harnesses(agents_spec, paths)
    apply_all_configs(
        repo_dir,
        harnesses,
        paths,
        minimal=minimal,
        with_optional=with_optional,
        with_web=with_web,
    )

    if sys.platform.startswith("linux") and "antigravity" in harnesses:
        status, msg = _check_linux_sandbox_rtk_sync(paths, _find_rtk_bin(paths))
        if status != "ok":
            print(f"[WARN] {msg}")
    return 0


# --- Health Check (--doctor) ---

def run_doctor(repo_dir: Path, harnesses: list[str], paths: HarnessPaths) -> int:
    fails = 0
    warns = 0

    def ok(msg: str) -> None:
        print(f"[PASS] {msg}")

    def warn(msg: str) -> None:
        nonlocal warns
        warns += 1
        print(f"[WARN] {msg}")

    def fail(msg: str) -> None:
        nonlocal fails
        fails += 1
        print(f"[FAIL] {msg}")

    def check_linked_or_present(dst: Path, src: Path, required: bool = True) -> None:
        if dst.is_symlink() and not dst.exists():
            fail(f"Dangling symlink: {dst}")
        elif is_linked_to(dst, src):
            ok(f"Linked OK: {dst} -> {src}")
        elif dst.exists():
            if src.is_file() and dst.is_file() and src.read_bytes() == dst.read_bytes():
                ok(f"Synced copy OK: {dst}")
            else:
                warn(f"Standalone/modified file (not linked to repo): {dst}")
        elif required:
            fail(f"Missing: {dst}")
        else:
            print(f"[INFO] Optional/full-profile item not installed: {dst}")

    def check_json(p: Path, required: bool = True) -> dict | None:
        if not p.is_file():
            if required:
                fail(f"Missing JSON config: {p}")
            return None
        parsed = load_json_lenient(p)
        if parsed is None:
            fail(f"Invalid JSON: {p}")
            return None
        ok(f"Valid JSON: {p}")
        return parsed

    def check_mcp_npx(raw_text: str, label: str) -> None:
        if "@playwright/mcp" in raw_text:
            if shutil.which("npx"):
                ok(f"npx on PATH (for {label} @playwright/mcp)")
            else:
                fail(f"@playwright/mcp referenced in {label} but npx not found on PATH")

    print(f"=== zero-g-harness doctor (OS={sys.platform}, harnesses={','.join(harnesses)}) ===")

    # 1. Core CLI wrappers, shared templates & ai-guard self-test
    check_linked_or_present(
        paths.shared_dir / "templates" / "AGENTS.md.template",
        repo_dir / "config" / "templates" / "AGENTS.md.template",
        required=True,
    )
    check_linked_or_present(
        paths.shared_dir / "templates" / "DESIGN.md.template",
        repo_dir / "config" / "templates" / "DESIGN.md.template",
        required=False,
    )
    for f in sorted((repo_dir / "bin").glob("ai-*")):
        target_bin = paths.bin_dir / (f"{f.name}.py" if IS_WIN else f.name)
        check_linked_or_present(target_bin, f, required=True)
        if IS_WIN:
            if (paths.bin_dir / f"{f.name}.cmd").is_file():
                ok(f"Windows CMD shim present: {paths.bin_dir / (f.name + '.cmd')}")
            else:
                fail(f"Missing Windows CMD shim: {paths.bin_dir / (f.name + '.cmd')}")

    guard_proc = subprocess.run([sys.executable, str(repo_dir / "bin" / "ai-guard"), "--self-test"], capture_output=True, text=True)
    if guard_proc.returncode == 0:
        ok("PreToolUse safety guardrail self-test passed (ai-guard)")
    else:
        fail(f"ai-guard --self-test failed: {guard_proc.stderr or guard_proc.stdout}")

    # 2. Subagent YAML validation in repo
    bad_tools = False
    for agent_file in sorted((repo_dir / "config" / "agents").glob("*.md")):
        txt = agent_file.read_text(encoding="utf-8")
        parts = txt.split("---", 2)
        if len(parts) >= 3:
            in_tools = False
            for line in parts[1].splitlines():
                if line.startswith("tools:"):
                    in_tools = True
                    continue
                if in_tools:
                    if re.match(r"^\s*-\s+", line):
                        t = re.sub(r"^\s*-\s+", "", line).strip()
                        if t and t not in ALLOWED_AGY_TOOLS:
                            fail(f"Invalid/unmapped Cortex tool '{t}' in {agent_file.name}")
                            bad_tools = True
                    elif re.match(r"^[^\s-]", line):
                        in_tools = False
    if not bad_tools:
        ok("Subagent tool allowlists valid across config/agents/*.md")

    # 3. RTK check
    rtk_bin = shutil.which("rtk")
    if rtk_bin:
        gain = subprocess.run([rtk_bin, "gain"], capture_output=True, text=True)
        if gain.returncode == 0:
            ver = subprocess.run([rtk_bin, "--version"], capture_output=True, text=True).stdout.strip() or "ok"
            ok(f"RTK active: {ver}")
        else:
            fail("rtk found on PATH but 'rtk gain' failed (wrong binary? expected rtk-ai/rtk)")
        if sys.platform.startswith("linux") and "antigravity" in harnesses:
            status, msg = _check_linux_sandbox_rtk_sync(paths, rtk_bin)
            if status == "ok":
                ok(msg)
            else:
                warn(msg)
    else:
        warn("rtk not found on PATH (shell compression inactive)")

    # 4. Per-harness checks
    if "antigravity" in harnesses:
        print("--- Checking: antigravity ---")
        check_linked_or_present(paths.agy_cfg / "GEMINI.md", repo_dir / "config" / "GEMINI.md", required=True)
        if IS_WIN:
            check_json(paths.agy_cfg / "hooks.json", required=True)
        else:
            check_linked_or_present(paths.agy_cfg / "hooks.json", repo_dir / "config" / "hooks.json", required=True)
            check_json(paths.agy_cfg / "hooks.json", required=True)
        check_linked_or_present(paths.agy_cfg / "templates" / "AGENTS.md.template", repo_dir / "config" / "templates" / "AGENTS.md.template", required=True)
        check_linked_or_present(paths.agy_cfg / "templates" / "DESIGN.md.template", repo_dir / "config" / "templates" / "DESIGN.md.template", required=False)
        check_linked_or_present(paths.agy_cfg / "agents" / "code-auditor.md", repo_dir / "config" / "agents" / "code-auditor.md", required=True)
        check_linked_or_present(paths.agy_cfg / "agents" / "test-runner.md", repo_dir / "config" / "agents" / "test-runner.md", required=True)
        check_linked_or_present(paths.agy_cfg / "agents" / "codebase-explorer.md", repo_dir / "config" / "agents" / "codebase-explorer.md", required=False)
        check_linked_or_present(paths.agy_cfg / "agents" / "code-implementer.md", repo_dir / "config" / "agents" / "code-implementer.md", required=False)

        for sub in ("skills", "rules", "agents", "plugins"):
            d = paths.agy_cfg / sub
            if d.is_dir():
                for bak in list(d.glob("*.bak")) + list(d.glob("*.bak.*")):
                    warn(f"Stray backup inside scanned customization dir: {bak}")

        local_rule = paths.agy_cfg / "rules" / "local.md"
        if local_rule.is_file():
            ltxt = local_rule.read_text(encoding="utf-8", errors="replace")
            if ltxt.startswith("---") and re.search(r"^trigger:\s*(always_on|model_decision|glob)", ltxt, re.MULTILINE):
                ok(f"Personal override rule valid: {local_rule}")
            else:
                warn(f"{local_rule} missing snake_case YAML frontmatter ('trigger: always_on')")

        mcp_obj = check_json(paths.agy_cfg / "mcp_config.json", required=True)
        mcp_raw = json.dumps(mcp_obj or {})
        for tool in ("context-mode", "repomix"):
            if shutil.which(tool):
                ok(f"{tool} on PATH")
            elif f'"{tool}"' in mcp_raw:
                fail(f"{tool} referenced in mcp_config.json but not found on PATH")
        check_mcp_npx(mcp_raw, "mcp_config.json")

        if (paths.agy_cfg / "plugins" / "rtk" / "hooks.json").is_file():
            ok(f"RTK Antigravity plugin hook present: {paths.agy_cfg / 'plugins' / 'rtk' / 'hooks.json'}")
        elif rtk_bin:
            warn(f"Missing {paths.agy_cfg / 'plugins' / 'rtk' / 'hooks.json'} (run: rtk init -g --agent antigravity)")

        agy_bin = shutil.which("agy")
        if agy_bin:
            ver = subprocess.run([agy_bin, "--version"], capture_output=True, text=True).stdout.strip() or "ok"
            ok(f"agy CLI on PATH ({ver})")
            m_proc = subprocess.run([agy_bin, "models"], capture_output=True, text=True)
            if m_proc.returncode == 0 and m_proc.stdout.strip():
                models_out = m_proc.stdout
                model_ids: set[str] = {"claude-opus-5-5-high"}
                for af in (repo_dir / "config" / "agents").glob("*.md"):
                    for m in re.findall(r"^model:\s*(\S+)", af.read_text(encoding="utf-8"), re.MULTILINE):
                        model_ids.add(m)
                for mid in sorted(model_ids):
                    if mid in models_out:
                        ok(f"Model ID active in agy: {mid}")
                    else:
                        fail(f"Model ID NOT found in 'agy models': {mid}")
            else:
                warn("Could not fetch 'agy models' (offline or not authenticated); skipped model ID check")
        else:
            warn("agy CLI not found on PATH (VS Code extension may still be used)")

    if "claude" in harnesses:
        print("--- Checking: claude ---")
        cmd_md = paths.claude_dir / "CLAUDE.md"
        if cmd_md.is_file() and MD_START in cmd_md.read_text(encoding="utf-8", errors="replace"):
            ok(f"Managed global rules present: {cmd_md}")
        else:
            fail(f"Missing zero-g-harness block in {cmd_md}")
        sdata = check_json(paths.claude_dir / "settings.json", required=True)
        if sdata and "ai-guard" in json.dumps(sdata):
            ok("Claude PreToolUse ai-guard hook registered")
        else:
            fail(f"ai-guard hook missing in {paths.claude_dir / 'settings.json'}")
        c_mcp = check_json(paths.claude_json, required=False)
        check_mcp_npx(json.dumps(c_mcp or {}), str(paths.claude_json))

    if "codex" in harnesses:
        print("--- Checking: codex ---")
        ag_md = paths.codex_dir / "AGENTS.md"
        if ag_md.is_file() and MD_START in ag_md.read_text(encoding="utf-8", errors="replace"):
            ok(f"Managed global rules present: {ag_md}")
        else:
            fail(f"Missing zero-g-harness block in {ag_md}")
        hdata = check_json(paths.codex_dir / "hooks.json", required=True)
        if hdata and "ai-guard" in json.dumps(hdata):
            ok("Codex PreToolUse ai-guard hook registered")
        else:
            fail(f"ai-guard hook missing in {paths.codex_dir / 'hooks.json'}")
        codex_cfg = paths.codex_dir / "config.toml"
        if codex_cfg.is_file():
            ok(f"Codex config present: {codex_cfg}")
            check_mcp_npx(codex_cfg.read_text(encoding="utf-8", errors="replace"), str(codex_cfg))
        else:
            fail(f"Missing {codex_cfg}")

    if "opencode" in harnesses:
        print("--- Checking: opencode ---")
        ag_md = paths.opencode_dir / "AGENTS.md"
        if ag_md.is_file() and MD_START in ag_md.read_text(encoding="utf-8", errors="replace"):
            ok(f"Managed global rules present: {ag_md}")
        else:
            fail(f"Missing zero-g-harness block in {ag_md}")
        check_linked_or_present(
            paths.opencode_dir / "plugins" / "ai-guard.ts",
            repo_dir / "config" / "plugins" / "opencode-ai-guard.ts",
            required=True,
        )
        oc_mcp = check_json(paths.opencode_config_file(), required=True)
        check_mcp_npx(json.dumps(oc_mcp or {}), str(paths.opencode_config_file()))

    if "pi" in harnesses:
        print("--- Checking: pi ---")
        ag_md = paths.pi_agent_dir / "AGENTS.md"
        if ag_md.is_file() and MD_START in ag_md.read_text(encoding="utf-8", errors="replace"):
            ok(f"Managed global rules present: {ag_md}")
        else:
            fail(f"Missing zero-g-harness block in {ag_md}")
        check_linked_or_present(
            paths.pi_agent_dir / "extensions" / "ai-guard.ts",
            repo_dir / "config" / "plugins" / "pi-ai-guard.ts",
            required=True,
        )

    if "cursor" in harnesses:
        print("--- Checking: cursor ---")
        if (paths.cursor_dir / "rules" / "zero-g-global.mdc").is_file():
            ok(f"Cursor global rule present: {paths.cursor_dir / 'rules' / 'zero-g-global.mdc'}")
        else:
            fail(f"Missing {paths.cursor_dir / 'rules' / 'zero-g-global.mdc'}")
        chooks = check_json(paths.cursor_dir / "hooks.json", required=True)
        if chooks and "ai-guard" in json.dumps(chooks):
            ok("Cursor preToolUse ai-guard hook registered")
        else:
            fail(f"ai-guard hook missing in {paths.cursor_dir / 'hooks.json'}")
        cur_mcp = check_json(paths.cursor_dir / "mcp.json", required=True)
        check_mcp_npx(json.dumps(cur_mcp or {}), str(paths.cursor_dir / "mcp.json"))

    if "copilot" in harnesses:
        print("--- Checking: copilot ---")
        ci_md = paths.copilot_dir / "copilot-instructions.md"
        if ci_md.is_file() and MD_START in ci_md.read_text(encoding="utf-8", errors="replace"):
            ok(f"Managed global rules present: {ci_md}")
        else:
            fail(f"Missing zero-g-harness block in {ci_md}")
        check_json(paths.copilot_dir / "hooks" / "zero-g-guard.json", required=True)
        check_json(paths.copilot_dir / "hooks" / "zero-g-guard-vscode.json", required=True)
        vs_mcp = check_json(paths.vscode_user_dir / "mcp.json", required=True)
        check_mcp_npx(json.dumps(vs_mcp or {}), str(paths.vscode_user_dir / "mcp.json"))

    print(f"=== Summary: {fails} failed, {warns} warnings ===")
    return 0 if fails == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="install",
        description="Cross-platform, multi-harness installer for zero-g-harness.",
    )
    p.add_argument(
        "--agents",
        default="auto",
        help="Target harnesses: 'auto' (default, detected), 'all', or comma-separated list "
             "(antigravity,claude,codex,opencode,pi,cursor,copilot)",
    )
    p.add_argument("--minimal", action="store_true", help="Lightweight profile (rules, RTK, Ponytail, ai-*, core agents, remote docs MCP)")
    p.add_argument("--links-only", action="store_true", help="Only apply local configs, hooks, subagents, MCP, and CLI wrappers (skip upstream installs)")
    p.add_argument("--with-optional", action="store_true", help="Also install optional modules (cpp-embedded-gem5 rule, code-tutor skill)")
    p.add_argument(
        "--with-web",
        "--web",
        dest="with_web",
        action="store_true",
        help="Also install web/frontend profile (Impeccable UI skill + Playwright MCP)",
    )
    p.add_argument("--doctor", action="store_true", help="Run cross-platform health check across active harnesses")
    p.add_argument("--update", action="store_true", help="Update installed upstream MCP servers, plugins, and skills")
    p.add_argument("--uninstall", action="store_true", help="Detach repo links to standalone copies and clean managed hooks/blocks")
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    repo_dir = Path(__file__).resolve().parent
    home = resolve_home()
    paths = HarnessPaths(home)
    harnesses = parse_harnesses(args.agents, paths)

    if args.doctor:
        return run_doctor(repo_dir, harnesses, paths)
    if args.uninstall:
        return run_uninstall(repo_dir, paths)
    if args.update:
        return run_update(
            repo_dir,
            harnesses,
            paths,
            agents_spec=args.agents,
            minimal=args.minimal,
            with_optional=args.with_optional,
            with_web=args.with_web,
        )

    print(f"=== Installing zero-g-harness (OS={sys.platform}, targets={','.join(harnesses)}) ===")
    install_cli_wrappers(repo_dir, paths)
    apply_all_configs(
        repo_dir,
        harnesses,
        paths,
        minimal=args.minimal,
        with_optional=args.with_optional,
        with_web=args.with_web,
    )

    if args.links_only:
        print("[OK] Local configuration & links applied. Run with --doctor to verify.")
        return 0

    install_upstream_packages(harnesses, paths, minimal=args.minimal, with_web=args.with_web)
    # Re-detect in auto mode in case rtk/context-mode initialized another harness dir (e.g. ~/.claude)
    if args.agents.strip().lower() == "auto":
        harnesses = parse_harnesses(args.agents, paths)
    # Re-ensure hooks and managed rule blocks after rtk/context-mode init patches
    apply_all_configs(
        repo_dir,
        harnesses,
        paths,
        minimal=args.minimal,
        with_optional=args.with_optional,
        with_web=args.with_web,
    )

    print("[OK] Setup complete. Run './install.sh --doctor' (or '.\\install.ps1 --doctor' on Windows) to verify.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

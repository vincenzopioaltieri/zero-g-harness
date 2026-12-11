# Study Index & Spaced Review Reference

Disclosed reference for [`code-tutor`](SKILL.md). Load when initializing, reading, or updating a persistent study registry.

## Location & Git Hygiene

- Default directory: `.agents/study/` inside the active workspace (`index.md` + optional `topics/<slug>.md`).
- On first creation inside a Git repo (or worktree), ensure `.agents/study/` is excluded locally so it stays invisible to `git status` and `ai-review`:
  - Resolve `EXCLUDE_FILE="$(git rev-parse --git-path info/exclude 2>/dev/null)"`; if non-empty, ensure its parent dir and file exist, then append `.agents/study/` if not already present.

## `index.md` Schema

```markdown
# Study Index — <Project or Course>

## Dependency Map
- `T1` -> `T2`, `T3`
- `T2` -> `T4`

## Topics

| ID | Topic | Scope (`file:line` / Ref) | Prereqs | Importance | Score (0-3) | Streak | Last Reviewed | Next Review | Open Gaps |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| T1 | [Attention & KV-Cache](topics/attention-kv-cache.md) | `src/model.py:120-210` | - | High | 2 | 0 | 2026-12-11 | 2026-12-14 | Prefill vs decode VRAM cost |
| T2 | Training Loop & AMP | `src/train.py:45-160` | T1 | High | 1 | 0 | 2026-12-11 | 2026-12-12 | `GradScaler.unscale_()` before clip |
| T3 | DataLoader & Packing | `src/data.py:10-95` | - | Med | 0 | 0 | - | due | Not traced yet |
```

- `Importance`: `High` (load-bearing / core exam topic), `Med`, `Low`.
- `Open Gaps`: one concrete phrase naming the exact misconception or untested nuance (or `-` when clean).

## Scoring & Leitner Schedule (0-3)

Get today's date (`YYYY-MM-DD`) from session metadata or `date +%F`; never guess dates.

| Score | Meaning | Streak Update | Next Review |
| :---: | :--- | :--- | :--- |
| `0` | Unseen / not yet tested | `0` | `due` |
| `1` | Misconception or stuck after hints | `0` | `today + 1d` |
| `2` | Partial understanding or solved with hints | `0` | `today + 3d` |
| `3` | Solid (passed Perturb or Trade-off without hints) | `Streak + 1` | `Streak 1`: `+7d`, `Streak 2`: `+14d`, `Streak >= 3`: `+30d` |

## Drill Selection Order

1. Eligible pool: topics whose `Prereqs` all have `Score >= 2` (or `-`).
2. Prioritize due topics (`Next Review <= today` or `due`), ranked by `Importance` (`High > Med > Low`), then lowest `Score`.
3. Frame the opening question directly around the topic's `Open Gaps` when non-empty.

## Topic Pages (`topics/<slug>.md` — Progressive Mini-Wiki)

- Create a linked topic page **only** for dense, cross-file, mathematical, or paper-to-code concepts worth re-reading before an oral exam; keep straightforward single-file code as `file:line` pointers in `index.md`.
- Keep each topic page under ~50 lines with four tight sections:
  1. **Core Principle & Invariants**
  2. **Code Map (`file:line` & shapes/state)**
  3. **Theory-vs-Code Delta & Trade-offs**
  4. **Oral-Exam Traps** (2-3 crisp pitfalls)
- **Optional bridge to `tutor-studio`**: To bring a codebase concept under FSRS-6 exam scheduling, copy its `topics/<slug>.md` file into `tutor-studio/courses/<course>/sources/external/` and run `/ingest-course` there (keeps `authority: "external"` and respects `tutor-studio`'s script-only state boundary).

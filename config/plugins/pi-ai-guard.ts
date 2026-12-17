import { spawn } from "node:child_process"
import { existsSync } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path"

// zero-g-harness Pi coding agent safety extension (also compatible with Oh My Pi).
// Delegates tool_call checks to `ai-guard` across Linux, macOS, and Windows.

type GuardVerdict = { decision?: string; reason?: string }

let warnedMissing = false

function resolveGuardScript(): string | null {
  const homes = [process.env.ZERO_G_HOME, homedir()].filter((h): h is string => Boolean(h))
  const candidates = [
    process.env.AI_GUARD_PATH,
    ...homes.flatMap((h) => [join(h, ".local", "bin", "ai-guard.py"), join(h, ".local", "bin", "ai-guard")]),
  ].filter((p): p is string => Boolean(p))
  for (const p of candidates) {
    if (existsSync(p)) return p
  }
  if (!warnedMissing) {
    warnedMissing = true
    console.warn("[ai-guard] script not found in ~/.local/bin; Pi PreToolUse guardrail inactive")
  }
  return null
}

function runGuard(scriptPath: string, toolName: string, input: unknown): Promise<GuardVerdict> {
  // Put `py` first on win32 to bypass the Microsoft Store `python.exe` App Execution Alias (exit 9009)
  const pyBins = process.platform === "win32" ? ["py", "python", "python3"] : ["python3", "python"]
  const payload = JSON.stringify({ tool: toolName, input: input ?? {} })

  const trySpawn = (idx: number): Promise<GuardVerdict> =>
    new Promise((resolve) => {
      if (idx >= pyBins.length) {
        if (!warnedMissing) {
          warnedMissing = true
          console.warn("[ai-guard] Python 3 not found on PATH; Pi PreToolUse guardrail inactive")
        }
        return resolve({ decision: "allow" })
      }
      const bin = pyBins[idx]
      const args = bin === "py" ? ["-3", scriptPath, "--agent", "json"] : [scriptPath, "--agent", "json"]
      let settled = false
      const finish = (val: GuardVerdict | Promise<GuardVerdict>) => {
        if (settled) return
        settled = true
        clearTimeout(timer)
        resolve(val)
      }

      const child = spawn(bin, args, { stdio: ["pipe", "pipe", "ignore"], windowsHide: true })
      let out = ""
      const timer = setTimeout(() => {
        console.warn("[ai-guard] timed out after 4000ms; failing open")
        child.kill()
        finish({ decision: "allow" })
      }, 4000)

      child.stdin.on("error", () => {})
      child.stdout.setEncoding("utf8")
      child.stdout.on("data", (chunk: string) => {
        out += chunk
      })
      child.on("error", () => {
        finish(trySpawn(idx + 1))
      })
      child.on("close", (code) => {
        if (code !== 0) {
          return finish(trySpawn(idx + 1))
        }
        if (!out.trim()) return finish({ decision: "allow" })
        try {
          finish(JSON.parse(out.trim()) as GuardVerdict)
        } catch {
          console.warn("[ai-guard] malformed JSON output; failing open")
          finish({ decision: "allow" })
        }
      })
      child.stdin.end(payload)
    })

  return trySpawn(0)
}

export default function (pi: any) {
  pi.on("tool_call", async (event: any, ctx: any) => {
    const script = resolveGuardScript()
    if (!script) return undefined
    const verdict = await runGuard(script, String(event?.toolName ?? ""), event?.input)
    const reason = verdict.reason ?? "Blocked by zero-g-harness security policy."

    if (verdict.decision === "deny") {
      return { block: true, reason: `[ai-guard] ${reason}` }
    }
    if (verdict.decision === "force_ask" || verdict.decision === "ask") {
      if (ctx?.hasUI && typeof ctx?.ui?.confirm === "function") {
        const approved = await ctx.ui.confirm("ai-guard", reason)
        if (!approved) {
          return { block: true, reason: `[ai-guard] User declined: ${reason}` }
        }
        return undefined
      }
      if (verdict.decision === "force_ask" && process.env.AI_GUARD_ALLOW_DESTRUCTIVE !== "1") {
        return {
          block: true,
          reason: `[ai-guard] ${reason} (headless mode; set AI_GUARD_ALLOW_DESTRUCTIVE=1 to override)`,
        }
      }
    }
    return undefined
  })
}

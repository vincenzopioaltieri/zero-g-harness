#Requires -Version 5.1
<#
.SYNOPSIS
  Native Windows PowerShell entrypoint for zero-g-harness.
.EXAMPLE
  .\install.ps1
  .\install.ps1 --agents all --with-optional
  .\install.ps1 --agents claude,codex,opencode,pi --minimal
  .\install.ps1 --doctor
#>
$ErrorActionPreference = "Stop"
$RepoDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Installer = Join-Path $RepoDir "install.py"
$VerCheck = "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"

# Re-join unquoted PowerShell comma-arrays (e.g. `--agents claude,codex`)
$NormalizedArgs = @()
foreach ($a in $args) {
    if ($a -is [System.Array]) {
        $NormalizedArgs += ($a -join ",")
    } else {
        $NormalizedArgs += [string]$a
    }
}

# Probe candidate interpreters (must be Python >= 3.9; skips MS Store python.exe alias 9009)
if (Get-Command py -ErrorAction SilentlyContinue) {
    $ErrorActionPreference = "Continue"
    & py -3 -c $VerCheck *> $null
    if ($LASTEXITCODE -eq 0) {
        & py -3 $Installer @NormalizedArgs
        exit $LASTEXITCODE
    }
}
foreach ($cand in @("python", "python3")) {
    if (Get-Command $cand -ErrorAction SilentlyContinue) {
        $ErrorActionPreference = "Continue"
        & $cand -c $VerCheck *> $null
        if ($LASTEXITCODE -eq 0) {
            & $cand $Installer @NormalizedArgs
            exit $LASTEXITCODE
        }
    }
}

Write-Error "[ERR] Python 3.9+ is required. Install it via: winget install Python.Python.3.12"
exit 1

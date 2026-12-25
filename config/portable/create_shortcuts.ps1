# Create shortcuts for the portable UGENE + OpenCloning package.
# Pure ASCII on purpose (works with Windows PowerShell 5.1 and 7).
# Creates shortcuts in the package root and on the current user's Desktop.
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File create_shortcuts.ps1 [-NoDesktop]
param([switch]$NoDesktop)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ws = New-Object -ComObject WScript.Shell

function Find-Launcher([string]$pattern) {
    $f = Get-ChildItem -LiteralPath $root -File -Filter $pattern | Select-Object -First 1
    if ($null -eq $f) { throw "Launcher not found: $pattern in $root" }
    return $f.FullName
}

function New-Shortcut([string]$lnkPath, [string]$target, [string]$iconPath, [string]$description) {
    $sc = $ws.CreateShortcut($lnkPath)
    $sc.TargetPath = $target
    $sc.WorkingDirectory = $root
    $sc.IconLocation = "$iconPath,0"
    $sc.Description = $description
    $sc.WindowStyle = 1
    $sc.Save()
    Write-Host "Created: $lnkPath"
}

$ugeneBat = Find-Launcher '*UGENE-OpenCloning.bat'
$mcpBat = Find-Launcher '*OpenCloningMCP.bat'
$ugeneIcon = Join-Path $root 'icons\ugene.ico'
$ocIcon = Join-Path $root 'icons\opencloning.ico'
if (-not (Test-Path -LiteralPath $ugeneIcon)) { throw "Missing icon: $ugeneIcon" }
if (-not (Test-Path -LiteralPath $ocIcon)) { throw "Missing icon: $ocIcon" }

$targets = @(
    @{ Name = 'UGENE + OpenCloning.lnk'; Target = $ugeneBat; Icon = $ugeneIcon; Desc = 'UGENE 53.1 + OpenCloning portable (Geneious-style theme)' },
    @{ Name = 'OpenCloning MCP.lnk'; Target = $mcpBat; Icon = $ocIcon; Desc = 'OpenCloning MCP server (http://localhost:8002/mcp)' }
)

foreach ($t in $targets) {
    New-Shortcut (Join-Path $root $t.Name) $t.Target $t.Icon $t.Desc
}

if (-not $NoDesktop) {
    $desktop = [Environment]::GetFolderPath('Desktop')
    if ($desktop -and (Test-Path -LiteralPath $desktop)) {
        foreach ($t in $targets) {
            New-Shortcut (Join-Path $desktop $t.Name) $t.Target $t.Icon $t.Desc
        }
    } else {
        Write-Warning "Desktop folder not found; skipped desktop shortcuts."
    }
}

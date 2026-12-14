<#
  Sentinari-Cleanup.ps1
  Tidies D:\Sentinari by MOVING clutter into D:\Sentinari_quarantine\<timestamp>\ (nothing is deleted).
  Default is a DRY RUN that only prints the plan. Add -Apply to actually move.
  Anything whose name is still referenced by live code/launchers is SKIPPED and reported.
  To undo: move the items back from the quarantine folder.
#>
param([switch]$Apply)

$Root = "D:\Sentinari"
$Quar = "D:\Sentinari_quarantine\" + (Get-Date -Format "yyyyMMdd-HHmm")

# Folders you asked to remove (plus pure caches). Missing ones are ignored.
$Folders = @("1-Gemini", "typst-fillable", "PDFAcro", "pdfagro", ".pytest_cache", ".vs")

# Root-level scratch files, notes dumps and backups.
$RootFiles = @(
    ".git.zip", "Book1.xlsx", "script1.py", "app_files.md", "feeback.md", "feedback2.md", "gemma_lab.md",
    "engineering_formulas_py.md", "theoretical_engineering_py.md", "where_agy_was_installed.md", "Oncology.md",
    "rd_paper_py.md", "rd_paper_updated.md", "settings.yaml.md", "START_GEMMA4bat.md",
    "launch-all..md", "launch-all._bat.md",
    "settings.yaml.pre-gemma-20261126-053614.bak", "START_GEMMA4.bat.pre-gemma-20261126-053614.bak",
    "start_gemma.bat.pre-gemma-20261126-053653.bak",
    "adversarial_battery.py", "providerblock.py", "ProviderBlocktest.py", "inspect_sqlite.py", "smoketest.py",
    "gemma.bat", "start_gemma.bat"
)

# Files that must keep working: scan these for references to anything we plan to move.
$Live = @()
foreach ($d in @("app", "scripts", "templates", "config")) {
    $p = Join-Path $Root $d
    if (Test-Path $p) {
        $Live += Get-ChildItem $p -Recurse -File -Include *.py, *.html, *.yaml, *.yml, *.bat, *.ps1 -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -notmatch "__pycache__" }
    }
}
$keep = @("run_smi.py", "launch-sentinari.bat", "launch-sentinari.sh", "START_GEMMA4.bat", "open_url.bat",
          "settings.yaml", "Dockerfile", "docker-compose.cloud.yml", "requirements.txt", "README.md")
foreach ($k in $keep) {
    $p = Join-Path $Root $k
    if (Test-Path $p) { $Live += Get-Item $p }
}

function Get-Refs([string]$name) {
    $Live | Select-String -Pattern $name -SimpleMatch -List -ErrorAction SilentlyContinue |
        ForEach-Object { $_.Path } | Select-Object -Unique
}

$Plan = @()
$Skipped = @()

$candidates = @()
foreach ($f in $Folders)   { $candidates += $f }
foreach ($f in $RootFiles) { $candidates += $f }
foreach ($c in $candidates) {
    $full = Join-Path $Root $c
    if (-not (Test-Path -LiteralPath $full)) { continue }
    $refs = @(Get-Refs $c)
    if ($refs.Count -gt 0) { $Skipped += [pscustomobject]@{ Item = $full; ReferencedBy = ($refs -join "; ") } }
    else { $Plan += $full }
}

# Backup copies inside app\ (*.bak)
$appDir = Join-Path $Root "app"
if (Test-Path $appDir) {
    Get-ChildItem $appDir -File -Filter *.bak -ErrorAction SilentlyContinue | ForEach-Object { $Plan += $_.FullName }
}

Write-Host ""
Write-Host "=== PLAN ($($Plan.Count) items) -> $Quar ===" -ForegroundColor Cyan
$Plan | ForEach-Object { Write-Host "  MOVE  $_" }
if ($Skipped.Count -gt 0) {
    Write-Host ""
    Write-Host "=== SKIPPED: still referenced by live files ===" -ForegroundColor Yellow
    $Skipped | ForEach-Object { Write-Host "  KEEP  $($_.Item)`n        used by: $($_.ReferencedBy)" }
}

if (-not $Apply) {
    Write-Host ""
    Write-Host "Dry run only. Nothing was moved. Re-run with -Apply to move the items above." -ForegroundColor Green
    return
}

foreach ($item in $Plan) {
    $rel = $item.Substring($Root.Length).TrimStart("\")
    $dest = Join-Path $Quar $rel
    try {
        New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
        Move-Item -LiteralPath $item -Destination $dest
        Write-Host "moved  $rel"
    } catch {
        Write-Host "FAILED $rel : $($_.Exception.Message)" -ForegroundColor Red
    }
}
Write-Host ""
Write-Host "Done. Check that Sentinari still starts, then delete $Quar when you are happy." -ForegroundColor Green

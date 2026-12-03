# Regenerates the mockup exports from the prototype with headless Microsoft Edge (already on Windows).
#   powershell -ExecutionPolicy Bypass -File design\tools\export-mockups.ps1 [-Scale 2]
# Output: design\mockups\desktop\*.png, design\mockups\mobile\*.png, design\mockups\QA-Assistant-Mockups.pdf,
#         design\mockups\design-system.png
# Heights below were measured from index.html?print=1 (window.QA_FRAME_SIZES). Re-measure after layout changes.
param([double]$Scale = 1)

$ErrorActionPreference = "Stop"
$design = Split-Path -Parent $PSScriptRoot
$proto = Join-Path $design "prototype"
$out = Join-Path $design "mockups"
$edge = @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $edge) { throw "Microsoft Edge not found." }
$profileDir = Join-Path $env:TEMP "qa-mockup-export-edge"
New-Item -ItemType Directory -Force (Join-Path $out "desktop"), (Join-Path $out "mobile") | Out-Null

function Get-FileUrl([string]$path, [string]$query) { ([System.Uri]$path).AbsoluteUri + $query }
function Invoke-Edge([string[]]$edgeArgs) {
  $base = @("--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--user-data-dir=$profileDir", "--force-device-scale-factor=$Scale", "--virtual-time-budget=4000")
  $p = Start-Process -FilePath $edge -ArgumentList ($base + $edgeArgs) -Wait -PassThru -WindowStyle Hidden
  if ($p.ExitCode -ne 0) { Write-Warning "Edge exited with $($p.ExitCode) for $($edgeArgs -join ' ')" }
}

# frame id, desktop height, mobile height (print label of 28px removed; minimum 900 / 844 like common device frames)
$frames = @(
  @("01-dashboard-analytics", 4170, 6601), @("02-dashboard-empty", 1107, 2430), @("03-dashboard-offline", 351, 533),
  @("04-submit-bug", 843, 1514), @("05-submit-bug-error", 916, 1606), @("06-review-bugs", 2809, 3958),
  @("07-review-edit-decision", 1024, 1563), @("08-review-no-results", 399, 737), @("09-login", 532, 549),
  @("10-login-error", 604, 621), @("11-register", 703, 754), @("12-bug-detail", 838, 1441), @("13-profile", 513, 1015),
  @("14-test-cases", 797, 2150), @("15-test-case-edit", 659, 1143), @("16-manage-users", 929, 2420)
)
$index = Join-Path $proto "index.html"
foreach ($f in $frames) {
  $id = $f[0]
  $dh = [Math]::Max($f[1], 900); $mh = [Math]::Max($f[2], 844)
  Invoke-Edge @("--window-size=1440,$dh", "--screenshot=$(Join-Path $out "desktop\$id.png")", (Get-FileUrl $index "?frame=$id"))
  Invoke-Edge @("--window-size=390,$mh", "--screenshot=$(Join-Path $out "mobile\$id.png")", (Get-FileUrl $index "?frame=$id&w=390"))
  Write-Host "exported $id"
}

# every screen, desktop and mobile, one page each, vector text
Invoke-Edge @("--no-pdf-header-footer", "--print-to-pdf=$(Join-Path $out 'QA-Assistant-Mockups.pdf')", (Get-FileUrl $index "?print=1"))
# design system sheet
Invoke-Edge @("--window-size=1440,8868", "--screenshot=$(Join-Path $out 'design-system.png')", (Get-FileUrl (Join-Path $proto "design-system.html") ""))
Invoke-Edge @("--no-pdf-header-footer", "--print-to-pdf=$(Join-Path $out 'design-system.pdf')", (Get-FileUrl (Join-Path $proto "design-system.html") ""))
Write-Host "done: $out"

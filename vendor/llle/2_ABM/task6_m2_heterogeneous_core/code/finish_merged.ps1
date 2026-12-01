$Host.UI.RawUI.WindowTitle = 'M2 merged audit, summary, figures'
Set-Location -LiteralPath 'D:/AAresearch/ABM/llle'
$m2python = 'C:/Users/stanb/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$m2root = 'D:/AAresearch/ABM/llle/2_ABM/task6_m2_heterogeneous_core'
$m2out = "$m2root/results/formal_surface_merged"
& $m2python -u "$m2root/analysis/audit_runs.py" $m2out
if ($LASTEXITCODE -ne 0) { Write-Host 'Audit failed'; exit 1 }
$m2audit = Get-Content "$m2out/audit/audit.json" -Raw | ConvertFrom-Json
if ($m2audit.problems.Count -ne 0 -or $m2audit.checked -ne 4420) { Write-Host 'Audit has problems or missing runs'; exit 1 }
& $m2python -u "$m2root/analysis/summarize.py" $m2out
if ($LASTEXITCODE -ne 0) { Write-Host 'Summary failed'; exit 1 }
& $m2python -u "$m2root/plotting/formal_surface_panels.py"
if ($LASTEXITCODE -ne 0) { Write-Host 'Plot failed'; exit 1 }
Write-Host 'All merged checks, summary and figures completed.'

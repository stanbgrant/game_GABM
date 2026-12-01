$Host.UI.RawUI.WindowTitle = 'M2 boundary validation - 70 runs'
Set-Location -LiteralPath 'D:/AAresearch/ABM/llle'
Write-Host '900 firms, 600 periods; g=0/.4/.8, nu=.2/.8 plus baseline; 10 repetitions.'
& 'C:/Users/stanb/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -u 'D:/AAresearch/ABM/llle/2_ABM/task6_m2_heterogeneous_core/code/run_edge_validation.py'
Write-Host "Exit code: $LASTEXITCODE"

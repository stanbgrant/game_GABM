$Host.UI.RawUI.WindowTitle = 'M2 local shard 111 parameter points'
Set-Location -LiteralPath 'D:/AAresearch/ABM/llle'
& 'C:/Users/stanb/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -u 'D:/AAresearch/ABM/llle/2_ABM/task6_m2_heterogeneous_core/code/paper_experiment.py' --config 'D:/AAresearch/ABM/llle/2_ABM/task6_m2_heterogeneous_core/configs/formal_surface_local.json' --out 'D:/AAresearch/ABM/llle/2_ABM/task6_m2_heterogeneous_core/results/formal_surface_local' --resume 2>&1 | Tee-Object -FilePath 'D:/AAresearch/ABM/llle/2_ABM/task6_m2_heterogeneous_core/results/formal_surface_local.log' -Append
Write-Host "Exit code: $LASTEXITCODE"

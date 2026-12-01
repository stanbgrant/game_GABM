$Host.UI.RawUI.WindowTitle = 'M2 large-scale validation - 2500 firms / 80 runs'
Set-Location -LiteralPath 'D:/AAresearch/ABM/llle'
Write-Host '2500 firms, 600 periods, g=0.3/0.4/0.5/0.7, 20 paired-seed repetitions.'
& 'C:/Users/stanb/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -u 'D:/AAresearch/ABM/llle/2_ABM/task6_m2_heterogeneous_core/code/run_local_scale_validation.py' --large
Write-Host "Exit code: $LASTEXITCODE"

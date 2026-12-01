$Host.UI.RawUI.WindowTitle = 'M2 local scale validation - 160 runs'
Set-Location -LiteralPath 'D:/AAresearch/ABM/llle'
Write-Host 'M2 independent-seed validation: 400 / 900 firms, 600 periods, 20 repeats per scenario.'
Write-Host 'g = 0.3, 0.4, 0.5, plus baseline 0.7. Log: results/local_scale.log'
& 'C:/Users/stanb/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -u 'D:/AAresearch/ABM/llle/2_ABM/task6_m2_heterogeneous_core/code/run_local_scale_validation.py'
Write-Host "Process exit code: $LASTEXITCODE"

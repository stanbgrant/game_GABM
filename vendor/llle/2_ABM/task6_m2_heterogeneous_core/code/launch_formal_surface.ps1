$Host.UI.RawUI.WindowTitle = 'M2 formal parameter surface - 4420 runs - resume enabled'
Set-Location -LiteralPath 'D:/AAresearch/ABM/llle'
Write-Host '900 firms / 600 periods / 221 parameter points / 20 repetitions.'
Write-Host 'Complete agent data retained. Restart this script to resume completed runs.'
& 'C:/Users/stanb/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -u 'D:/AAresearch/ABM/llle/2_ABM/task6_m2_heterogeneous_core/code/run_formal_surface.py'
Write-Host "Exit code: $LASTEXITCODE"

@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python scripts\zzai.py setup
) else (
  py -3 scripts\zzai.py setup
)
pause

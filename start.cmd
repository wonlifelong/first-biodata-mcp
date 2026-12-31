@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
uv run --locked python -m biodata
if errorlevel 1 echo Check network and docs/quickstart.zh-CN.md
pause

@echo off
setlocal
set "launcher=%~dp0Start-Prototype.ps1"
if not exist "%launcher%" set "launcher=C:\Users\kdear\Documents\Codex\2026-11-26\new-chat\ai-project-risk-advisor\Start-Prototype.ps1"
echo Starting Risk Advisor. Please keep this window open until the dashboard appears.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%launcher%"
if errorlevel 1 pause

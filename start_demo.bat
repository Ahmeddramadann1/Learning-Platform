@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
    py preview_courses.py
) else (
    python preview_courses.py
)
pause

@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "PY_CMD="

for /f "delims=" %%I in ('where python 2^>nul') do (
    echo "%%I" | findstr /I "WindowsApps" >nul
    if errorlevel 1 (
        if not defined PY_CMD set "PY_CMD=%%I"
    )
)

if not defined PY_CMD (
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 -c "import sys" >nul 2>nul
        if not errorlevel 1 set "PY_CMD=py -3"
    )
)

if not defined PY_CMD (
    for %%P in (
        "%USERPROFILE%\miniconda3\python.exe"
        "%USERPROFILE%\anaconda3\python.exe"
        "C:\Miniconda3\python.exe"
        "C:\ProgramData\miniconda3\python.exe"
        "D:\Miniconda3\python.exe"
        "D:\Software\Miniconda\python.exe"
        "D:\Software\Miniconda3\python.exe"
        "D:\Anaconda3\python.exe"
    ) do (
        if not defined PY_CMD if exist "%%~P" set "PY_CMD=%%~P"
    )
)

if not defined PY_CMD (
    echo [ERROR] Python 3.9+ / Miniconda not found in PATH or common folders.
    echo Please install Miniconda or run "python install.py" inside Anaconda Prompt.
    echo.
    pause
    exit /b 1
)

chcp 65001 >nul
echo [INFO] Using Python: %PY_CMD%
if /I "%PY_CMD%"=="py -3" (
    py -3 "%~dp0install.py" %*
) else (
    "%PY_CMD%" "%~dp0install.py" %*
)

echo.
pause

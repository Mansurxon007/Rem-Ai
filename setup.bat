@echo off
TITLE Rem-Ai Windows 10 Avtomatik O'rnatish
cd /d "%~dp0"

if not exist "%~dp0install_win10.ps1" (
    echo [!] install_win10.ps1 topilmadi. Butun Rem-Ai papkasini ko'chiring!
    pause
    exit /b 1
)

if not exist "%~dp0main.py" (
    echo [!] main.py topilmadi. Butun Rem-Ai papkasini ko'chiring!
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_win10.ps1" %*
if %errorlevel% neq 0 (
    echo [!] O'rnatishda xatolik yuz berdi.
    pause
    exit /b %errorlevel%
)

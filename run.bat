@echo off
cd /d "%~dp0"
if not exist "rumah_sakit.py" (
    echo File rumah_sakit.py tidak ditemukan.
    echo Ekstrak ZIP dulu, lalu simpan run.bat satu folder dengan rumah_sakit.py
    pause
    exit /b 1
)

set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY (
    echo Python belum terpasang.
    echo Unduh di https://www.python.org/downloads/
    echo Saat memasang, centang "Add python.exe to PATH".
    pause
    exit /b 1
)

%PY% rumah_sakit.py
if errorlevel 1 (
    echo.
    echo Aplikasi gagal dijalankan. Foto atau salin pesan error di atas.
    pause
)

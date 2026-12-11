@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if not errorlevel 1 (
    py -3 "%~dp0hybrid\launcher.py"
    goto selesai
)

where python >nul 2>nul
if not errorlevel 1 (
    python "%~dp0hybrid\launcher.py"
    goto selesai
)

echo.
echo Python 3.8 atau lebih baru belum ditemukan.
echo Pasang Python 3 lalu jalankan kembali RUN_HYBRID.bat.
echo Pilih opsi Add Python to PATH saat instalasi.
echo.
pause

:selesai
endlocal

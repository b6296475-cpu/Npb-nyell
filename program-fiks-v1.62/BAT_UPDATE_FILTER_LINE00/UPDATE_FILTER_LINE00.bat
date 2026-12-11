@echo off
setlocal
 title UPDATE OTOMATIS FILTER PLU LINE 00 - PROGRAM FIKS
cd /d "%~dp0"
echo ============================================================
echo   UPDATE OTOMATIS FILTER PLU LINE 00 - PROGRAM FIKS
echo ============================================================
echo.
where powershell.exe >nul 2>&1
if errorlevel 1 (
  echo ERROR: Windows PowerShell tidak ditemukan.
  pause
  exit /b 1
)
if not exist "%~dp0Update_Filter_Line00.ps1" (
  echo ERROR: Update_Filter_Line00.ps1 tidak ditemukan.
  pause
  exit /b 1
)
echo Pilih Excel daftar PLU, lalu pilih folder utama Program Fiks.
echo BAT akan memperbarui app\index.html secara langsung.
echo.
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0Update_Filter_Line00.ps1"
if errorlevel 1 (
  echo.
  echo PROSES GAGAL. Tidak ada perubahan jika validasi gagal.
) else (
  echo.
  echo SELESAI. Logika filter LINE 00 Program Fiks telah diperbarui.
)
echo.
pause
endlocal

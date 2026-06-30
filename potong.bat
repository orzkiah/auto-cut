@echo off
REM Launcher Auto Cut - tinggal jalankan: potong.bat <link-youtube>
setlocal

if "%~1"=="" (
    set /p URL="Masukkan link YouTube: "
) else (
    set URL=%~1
)

python "%~dp0auto_cut.py" "%URL%" %2 %3 %4 %5
echo.
pause

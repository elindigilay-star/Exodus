@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: no se encontro .venv\Scripts\python.exe
    pause
    exit /b 1
)

".venv\Scripts\python.exe" guardar_correo.py
if errorlevel 1 (
    pause
    exit /b 1
)

powershell.exe -NoProfile -Command "if (Test-NetConnection 127.0.0.1 -Port 5000 -InformationLevel Quiet -WarningAction SilentlyContinue) { exit 1 } else { exit 0 }"
if errorlevel 1 (
    echo.
    echo Ya hay una aplicacion abierta en http://127.0.0.1:5000
    echo La contrasena ya quedo guardada.
    echo Cierra esa ventana con Ctrl+C y vuelve a abrir la app normalmente.
    echo.
    pause
    exit /b 1
)

echo.
echo Iniciando EXODUS Contable...
echo.
".venv\Scripts\python.exe" run.py

echo.
echo La aplicacion se detuvo.
pause

@echo off
setlocal
cd /d "%~dp0"

REM ============================================================================
REM  EXODUS Contable - iniciar con Gmail para envio de colillas
REM  La contraseña de aplicacion NO se guarda en este archivo.
REM ============================================================================

set "EXODUS_SMTP_HOST=smtp.gmail.com"
set "EXODUS_SMTP_PORT=587"
set "EXODUS_SMTP_SECURITY=starttls"
set "EXODUS_SMTP_TIMEOUT=15"

set "EXODUS_SMTP_USER=drfffgtt@gmail.com"
set /p "EXODUS_SMTP_USER=Correo Gmail [%EXODUS_SMTP_USER%]: "
set "EXODUS_SMTP_FROM=%EXODUS_SMTP_USER%"

set "EXODUS_SMTP_PASSWORD="
set /p "EXODUS_SMTP_PASSWORD=Contrasena de aplicacion (16 caracteres, sin espacios): "

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: no se encontro .venv\Scripts\python.exe
    pause
    exit /b 1
)

echo.
echo Iniciando EXODUS Contable con Gmail configurado...
echo.
".venv\Scripts\python.exe" run.py

echo.
echo La aplicacion se detuvo.
pause

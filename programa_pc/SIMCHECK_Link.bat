@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Falta o Python 3 / Python 3 is missing: https://www.python.org/downloads/
  pause
  exit /b
)
py -3 -c "import serial" 2>nul
if errorlevel 1 (
  echo Instalando o pyserial / Installing pyserial...
  py -3 -m pip install pyserial
)
start "" pyw -3 simcheck_link_v1.03.py %*

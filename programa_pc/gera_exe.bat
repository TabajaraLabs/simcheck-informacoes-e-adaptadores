@echo off
cd /d "%~dp0"
rem Cria SIMCHECK_Link.exe na pasta dist, para usar em PC sem Python
py -3 -m pip install pyserial pyinstaller
py -3 -m PyInstaller --noconfirm --onefile --windowed --name SIMCHECK_Link --hidden-import serial.tools.list_ports simcheck_link_v1.01.py
echo.
echo Pronto: dist\SIMCHECK_Link.exe
pause

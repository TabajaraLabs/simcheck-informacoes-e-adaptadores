@echo off
cd /d "%~dp0"
rem Cria dist\SIMCHECK_Link.exe, para PC sem Python / builds an .exe for PCs without Python
py -3 -m pip install pyserial pyinstaller
py -3 -m PyInstaller --noconfirm --onefile --windowed --name SIMCHECK_Link --hidden-import serial.tools.list_ports simcheck_link_v1.02.py
echo.
echo OK: dist\SIMCHECK_Link.exe
pause

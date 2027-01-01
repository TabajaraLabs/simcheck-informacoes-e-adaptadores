@echo off
cd /d "%~dp0"
rem Ponte serial do SIMCHECK: 9600 8N1. Troque a porta se precisar / change the port if needed.
py -3 ponte_simcheck_v2.py --port COM9 --dir "%~dp0serial" %*
pause

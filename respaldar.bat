@echo off
cd /d "%~dp0"
python respaldar.py
exit /b %errorlevel%
REM Tarea diaria a las 02:00 (ejecutar una vez en cmd, sustituyendo RUTA_COMPLETA):
REM schtasks /Create /SC DAILY /ST 02:00 /TN "RespaldoLogisticaGM" /TR "\"RUTA_COMPLETA\respaldar.bat\""

@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo Execute primeiro Instalar_App_Financeiro.bat.& pause & exit /b 1)
".venv\Scripts\python.exe" run.py
pause

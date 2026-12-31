@echo off
cd /d "%~dp0"
where py >nul 2>nul || (echo Instale Python 3.11 ou superior e marque Add Python to PATH.& pause & exit /b 1)
py -3 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (echo Erro na instalacao.& pause & exit /b 1)
echo Instalacao concluida. Execute Iniciar_App_Financeiro.bat
pause

@echo off
chcp 65001 >nul
cd /d "%~dp0"

set PY=python
where py >nul 2>nul
if %errorlevel%==0 set PY=py

if not exist ".venv\Scripts\python.exe" (
  echo Primeira execucao: instalando as dependencias, aguarde alguns minutos...
  %PY% -m venv .venv
  if errorlevel 1 goto erro
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto erro
)

echo Conferindo as dependencias...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
if errorlevel 1 goto erro

echo Abrindo o programa no navegador. Para encerrar, feche esta janela.
".venv\Scripts\python.exe" -m streamlit run app.py
pause
goto :eof

:erro
echo.
echo Nao foi possivel preparar o ambiente.
echo Verifique se o Python 3.10 ou mais recente esta instalado (python.org)
echo e se a opcao "Add python.exe to PATH" foi marcada na instalacao.
pause

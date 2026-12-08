@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (
  py -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo 依賴安裝失敗，請確認網路連線與 Python 環境。
  pause
  exit /b 1
)
python app.py
pause

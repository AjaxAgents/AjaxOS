@echo off
REM Start AjaxOS on Windows: creates a private Python environment the first time, then runs the server.
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv (
  echo First run: setting up, about a minute...
  %PY% -m venv .venv || goto :nopython
  .venv\Scripts\python -m pip install --quiet --upgrade pip
  .venv\Scripts\pip install --quiet -r requirements.txt
)
.venv\Scripts\python -m ajaxos %*
goto :eof
:nopython
echo Python 3.11 or newer is needed. Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
pause

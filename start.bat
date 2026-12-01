@echo off
REM ============================================================================
REM  Start AjaxOS on Windows. Double-click this file.
REM
REM  ELI5: the first time, it makes a private copy of Python just for AjaxOS and
REM  installs what AjaxOS needs (about a minute). Then it starts the website and
REM  opens your browser. Close this window to stop AjaxOS.
REM
REM  The Python environment and the database live in %LOCALAPPDATA%\AjaxOS -
REM  NOT next to this file - because this folder may be synced by OneDrive, and
REM  synced folders and databases do not mix.
REM ============================================================================
setlocal
cd /d "%~dp0"
set "HOME_DIR=%LOCALAPPDATA%\AjaxOS"
set "VENV=%HOME_DIR%\venv"
set "LAD=%LOCALAPPDATA:\=/%"
if not defined AJAXOS_DATABASE_URL set "AJAXOS_DATABASE_URL=sqlite:///%LAD%/AjaxOS/ajaxos.db"
if not exist "%HOME_DIR%" mkdir "%HOME_DIR%"

where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
if not exist "%VENV%\Scripts\python.exe" (
  echo First run: setting up AjaxOS, about a minute...
  %PY% -m venv "%VENV%" || goto :nopython
  "%VENV%\Scripts\python" -m pip install --quiet --upgrade pip
)
REM Quick when nothing changed; picks up new requirements after an update.
"%VENV%\Scripts\python" -m pip install --quiet --disable-pip-version-check -r requirements.txt || goto :nopip
"%VENV%\Scripts\python" -m ajaxos %*
goto :eof

:nopython
echo.
echo Python 3.11 or newer is needed. Install it from https://www.python.org/downloads/
echo and tick "Add python.exe to PATH", then double-click start.bat again.
pause
goto :eof

:nopip
echo.
echo Could not install AjaxOS requirements. Check the internet connection (or company proxy) and try again.
pause

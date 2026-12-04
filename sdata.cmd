@echo off
rem Runs tools\sdata.py, the SteerSight data helper. Start with: sdata setup
setlocal
set "ROOT=%~dp0"
if exist "%ROOT%.venv\Scripts\python.exe" goto venv
where py >nul 2>nul
if not errorlevel 1 goto pylauncher
where python >nul 2>nul
if not errorlevel 1 goto python
echo sdata needs Python 3.9 or newer: install it from python.org or the Microsoft Store. 1>&2
exit /b 1
:venv
"%ROOT%.venv\Scripts\python.exe" "%ROOT%tools\sdata.py" %*
exit /b %errorlevel%
:pylauncher
py -3 "%ROOT%tools\sdata.py" %*
exit /b %errorlevel%
:python
python "%ROOT%tools\sdata.py" %*
exit /b %errorlevel%

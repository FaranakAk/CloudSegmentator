@echo off
rem IDC MRI Anatomy Explorer: double-click to start a local web server and open the dashboard.
rem Close this window (or press Ctrl+C) to stop the server.
setlocal
cd /d "%~dp0"
title IDC MRI Anatomy Explorer

set "PY=%~dp0..\idc_mri_cohort_v2\.venvs\cohortchar-idc25\Scripts\python.exe"
set "PYARGS="
if exist "%PY%" goto run

where py >nul 2>nul
if %errorlevel%==0 (
  set "PY=py"
  set "PYARGS=-3"
  goto run
)

rem "python" may be the Microsoft Store placeholder; check that it really runs.
python -c "import sys" >nul 2>nul
if %errorlevel%==0 (
  set "PY=python"
  goto run
)

echo Python 3 was not found.
echo Install Python 3 from https://www.python.org/ or open
echo   standalone\idc_mri_anatomy_explorer_standalone.html
echo directly in your browser; it needs no server.
pause
exit /b 1

:run
"%PY%" %PYARGS% -I -B "%~dp0tools\serve.py" %*
if errorlevel 1 pause

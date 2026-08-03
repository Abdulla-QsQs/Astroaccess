@echo off
setlocal
set "ASTRO_ROOT=%~dp0"
set "ASTRO_PYTHON=%ASTRO_ROOT%.venv\Scripts\python.exe"
set "ASTROACCESS_OUTPUT_DIR=%ASTRO_ROOT%outputs"

if not exist "%ASTRO_PYTHON%" (
  call "%ASTRO_ROOT%setup.bat"
  if errorlevel 1 exit /b 1
)

"%ASTRO_PYTHON%" -m astroaccess.cli %*
exit /b %ERRORLEVEL%

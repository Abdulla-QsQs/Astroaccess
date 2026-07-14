@echo off
where py >nul 2>nul
if %ERRORLEVEL%==0 (
  py -3.11 -m astroaccess.cli %*
) else (
  python -m astroaccess.cli %*
)
exit /b %ERRORLEVEL%

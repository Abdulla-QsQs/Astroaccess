@echo off
where py >nul 2>nul
if %ERRORLEVEL%==0 (
  py -3.11 -m astroaccess.cli view %*
) else (
  python -m astroaccess.cli view %*
)
exit /b %ERRORLEVEL%

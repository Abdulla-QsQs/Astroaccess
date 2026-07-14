@echo off
python -m astroaccess.cli view %*
exit /b %ERRORLEVEL%


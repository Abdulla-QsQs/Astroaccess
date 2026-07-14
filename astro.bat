@echo off
python -m astroaccess.cli %*
exit /b %ERRORLEVEL%

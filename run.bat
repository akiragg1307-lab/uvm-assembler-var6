@echo off
set PYTHONUTF8=1
if "%1"=="asm" goto :asm
if "%1"=="run" goto :run
if "%1"=="test" goto :test
echo Usage: run.bat [asm^|run^|test] [args...]
exit /b 0

:asm
shift
python -m src.assembler %1 %2 %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

:run
shift
python -m src.interpreter %1 %2 %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

:test
python -m pytest -v
exit /b %errorlevel%

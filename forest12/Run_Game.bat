@echo off
setlocal
pushd "%~dp0" || goto :error

if not exist ".venv\Scripts\python.exe" (
    echo Creating the Python environment...
    if exist ".venv\.setup-complete" (
        del ".venv\.setup-complete" || goto :failed
    )
    where py >nul 2>&1
    if errorlevel 1 (
        python -m venv .venv || goto :failed
    ) else (
        py -m venv .venv || goto :failed
    )
)

if not exist ".venv\.setup-complete" (
    echo Installing game requirements...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :failed
    type nul > ".venv\.setup-complete" || goto :failed
)

".venv\Scripts\python.exe" game.py || goto :failed
popd
exit /b 0

:failed
popd
:error
echo.
echo Treasure Trail stopped with an error. See the details above.
pause
exit /b 1

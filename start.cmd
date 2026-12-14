@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"
if /I "%~1"=="--setup" goto setup
if not exist "%PY%" (
    echo Run start.cmd --setup first. See README.md for Python 3.11 x64.
    goto fail
)
"%PY%" app.py %*
if errorlevel 1 goto fail
goto done

:setup
if exist "%PY%" goto install
where py >nul 2>&1
if errorlevel 1 goto usepython
py -3.11 -m venv .venv
if errorlevel 1 goto fail
goto install
:usepython
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 11) or sys.maxsize < 2**32)"
if errorlevel 1 goto fail
python -m venv .venv
if errorlevel 1 goto fail

:install
"%PY%" -c "import sys; sys.exit(sys.version_info[:2] != (3, 11) or sys.maxsize < 2**32)"
if errorlevel 1 goto fail
rem pip 24 can abort a partial download even with connection retries enabled.
for /L %%N in (1,1,3) do (
    echo Installing dependencies [%%N/3] ...
    "%PY%" -m pip install --disable-pip-version-check --timeout 120 --only-binary=:all: -r requirements.txt
    if not errorlevel 1 goto models
)
echo Dependency installation failed. If pip timed out, check your network and rerun start.cmd --setup.
goto fail

:models
"%PY%" model_files.py
if errorlevel 1 goto fail
"%PY%" app.py --check
if errorlevel 1 goto fail
echo Ready. Run start.cmd to open the camera.
:done
popd
exit /b 0

:fail
echo See the error above and README.md for troubleshooting.
popd
pause
exit /b 1

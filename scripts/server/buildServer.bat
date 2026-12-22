@echo off
setlocal EnableExtensions

title Galaxy AI Server and CLI Runtime Builder

for %%I in ("%~dp0..\..") do set "PROJECT_ROOT=%%~fI"
set "BACKEND=%PROJECT_ROOT%\.galaxy\server"
set "PACKAGING=%BACKEND%\packaging"
set "VENV=%BACKEND%\.venv"
set "PYTHON=%VENV%\Scripts\python.exe"
set "REQUIREMENTS=%BACKEND%\requirements.txt"
set "BUILD_REQUIREMENTS=%PACKAGING%\requirements-build.txt"
if defined GALAXY_BUILD_OUTPUT (
    set "FINAL_OUTPUT=%GALAXY_BUILD_OUTPUT%"
) else (
    set "FINAL_OUTPUT=%PROJECT_ROOT%\build\server"
)
set "STAGING_OUTPUT=%FINAL_OUTPUT%-staging"

if not exist "%PACKAGING%\setup.py" (
    echo [ERROR] Backend packaging setup.py was not found.
    exit /b 1
)
if not exist "%REQUIREMENTS%" (
    echo [ERROR] Backend requirements.txt was not found.
    exit /b 1
)

if exist "%PYTHON%" goto :python_ready

echo [INFO] Creating the backend Python environment...
where py >nul 2>&1
if "%ERRORLEVEL%"=="0" goto :create_with_launcher

where python >nul 2>&1
if not "%ERRORLEVEL%"=="0" (
    echo [ERROR] Python 3.10 or newer is required.
    exit /b 1
)
python -m venv "%VENV%"
if not "%ERRORLEVEL%"=="0" (
    echo [ERROR] Could not create the backend virtual environment.
    exit /b 1
)
goto :python_ready

:create_with_launcher
py -3 -m venv "%VENV%"
if not "%ERRORLEVEL%"=="0" (
    echo [ERROR] Could not create the backend virtual environment.
    exit /b 1
)

:python_ready

echo [INFO] Checking the backend Python version...
"%PYTHON%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)"
if not "%ERRORLEVEL%"=="0" (
    echo [ERROR] Python 3.10 or newer is required.
    exit /b 1
)

echo [INFO] Resolving and installing backend plus packaging requirements together...
"%PYTHON%" -m pip install --disable-pip-version-check -r "%REQUIREMENTS%" -r "%BUILD_REQUIREMENTS%"
if not "%ERRORLEVEL%"=="0" (
    echo [ERROR] Backend and packaging dependencies could not be resolved together.
    exit /b 1
)

echo [INFO] Checking installed dependency compatibility...
"%PYTHON%" -m pip check
if not "%ERRORLEVEL%"=="0" (
    echo [ERROR] Installed backend and packaging requirements conflict. Resolve the reported versions before building.
    exit /b 1
)

pushd "%BACKEND%"
echo [INFO] Packaging standalone server, CLI, and runtime executables...
set "GALAXY_SERVER_PACKAGE_OUTPUT=%STAGING_OUTPUT%"
"%PYTHON%" "%PACKAGING%\setup.py" build_exe
set "BUILD_RESULT=%ERRORLEVEL%"
popd
if not "%BUILD_RESULT%"=="0" (
    echo [ERROR] Standalone server/CLI packaging failed.
    exit /b %BUILD_RESULT%
)

"%PYTHON%" "%PROJECT_ROOT%\scripts\server\publishServerBuild.py" "%STAGING_OUTPUT%" "%FINAL_OUTPUT%"
if not "%ERRORLEVEL%"=="0" (
    echo [ERROR] Package was built, but could not be published to the requested output folder. Close Galaxy if it is running and retry.
    exit /b 1
)

echo.
echo [OK] Standalone runtime published in "%FINAL_OUTPUT%". Source .env and runtime data were not copied.
echo Executables: "Galaxy Runtime.exe", "Galaxy Server.exe", "Galaxy CLI.exe"
echo Run: "%FINAL_OUTPUT%\Galaxy Runtime.exe" server=true agent=false
exit /b 0

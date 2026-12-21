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

if not exist "%PYTHON%" (
    where py >nul 2>&1
    if not errorlevel 1 (
        py -3 -m venv "%VENV%"
    ) else (
        where python >nul 2>&1
        if errorlevel 1 (
            echo [ERROR] Python 3.10 or newer is required.
            exit /b 1
        )
        python -m venv "%VENV%"
    )
    if errorlevel 1 (
        echo [ERROR] Could not create the backend virtual environment.
        exit /b 1
    )
)

"%PYTHON%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)"
if errorlevel 1 (
    echo [ERROR] Python 3.10 or newer is required.
    exit /b 1
)

"%PYTHON%" -m pip install --disable-pip-version-check -r "%REQUIREMENTS%"
if errorlevel 1 (
    echo [ERROR] Backend dependencies could not be installed.
    exit /b 1
)

"%PYTHON%" -m pip install --disable-pip-version-check -r "%BUILD_REQUIREMENTS%"
if errorlevel 1 (
    echo [ERROR] cx_Freeze build dependencies could not be installed.
    exit /b 1
)

"%PYTHON%" -m pip check
if errorlevel 1 (
    echo [ERROR] Installed backend and packaging requirements conflict. Resolve the reported versions before building.
    exit /b 1
)

pushd "%BACKEND%"
set "GALAXY_SERVER_PACKAGE_OUTPUT=%STAGING_OUTPUT%"
"%PYTHON%" "%PACKAGING%\setup.py" build_exe
set "BUILD_RESULT=%ERRORLEVEL%"
popd
if not "%BUILD_RESULT%"=="0" (
    echo [ERROR] Standalone server/CLI packaging failed.
    exit /b %BUILD_RESULT%
)

"%PYTHON%" "%PROJECT_ROOT%\scripts\server\publishServerBuild.py" "%STAGING_OUTPUT%" "%FINAL_OUTPUT%"
if errorlevel 1 (
    echo [ERROR] Package was built, but could not be published to the requested output folder. Close Galaxy if it is running and retry.
    exit /b 1
)

echo.
echo [OK] Standalone runtime published in "%FINAL_OUTPUT%". Source .env and runtime data were not copied.
echo Executables: server_cli_launcher.exe, galaxy_server_runtime.exe, galaxy_cli_runtime.exe
echo Run: "%FINAL_OUTPUT%\server_cli_launcher.exe" server=true agent=false
exit /b 0

@echo off
setlocal EnableExtensions
title Galaxy Installer - Windows Release Builder
set "REPO_ROOT=%~dp0..\..\.."
for %%I in ("%REPO_ROOT%") do set "REPO_ROOT=%%~fI"
set "INSTALLER_DIR=%REPO_ROOT%\.installer"
set "PACKAGER=%~dp0Build-SingleFileBundle.ps1"
set "OUTPUT=%REPO_ROOT%\build\installers\windows\Galaxy Installer Windows x64.exe"

:: Enable ANSI colors on current Windows terminals.
for /F %%e in ('echo prompt $E^| cmd') do set "ESC=%%e"
set "CYAN=%ESC%[96m"
set "BLUE=%ESC%[94m"
set "GREEN=%ESC%[92m"
set "YELLOW=%ESC%[93m"
set "RED=%ESC%[91m"
set "DIM=%ESC%[90m"
set "RESET=%ESC%[0m"

for /f "delims=" %%K in ('powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Read-PublicSigningKey.ps1"') do set "GALAXY_INSTALLER_SIGNING_PUBLIC_KEY=%%K"
if not defined GALAXY_INSTALLER_SIGNING_PUBLIC_KEY (
  echo %RED%  ERROR:%RESET% GALAXY_INSTALLER_SIGNING_PUBLIC_KEY is missing from the root .env, .installer\.env, or process environment.
  goto :failed
)
if not defined GALAXY_INSTALLER_SIGNING_KEY_ID set "GALAXY_INSTALLER_SIGNING_KEY_ID=galaxy-release-v1"
set "KEY_VALID="
for /f %%V in ('powershell.exe -NoProfile -Command "if ($env:GALAXY_INSTALLER_SIGNING_PUBLIC_KEY -match '^[a-fA-F0-9]{64}$') { 'yes' }"') do set "KEY_VALID=%%V"
if not "%KEY_VALID%"=="yes" (
  echo %RED%  ERROR:%RESET% The installer public key must be exactly 32 raw bytes as 64 hex characters.
  goto :failed
)

cls
echo %CYAN%  GALAXY  /  WINDOWS INSTALLER BUILDER%RESET%
echo %DIM%  ------------------------------------------------------------%RESET%
echo.
echo %BLUE%  [01/04]%RESET% Cleaning previous Flutter build...
if not exist "%INSTALLER_DIR%\pubspec.yaml" goto :installer_missing
pushd "%INSTALLER_DIR%"
if errorlevel 1 goto :installer_missing
call flutter clean
if errorlevel 1 goto :flutter_failed

echo.
echo %BLUE%  [02/04]%RESET% Resolving Flutter packages...
call flutter pub get
if errorlevel 1 goto :flutter_failed

echo.
echo %BLUE%  [03/04]%RESET% Building Galaxy Installer for Windows x64...
call flutter build windows --release --dart-define=GALAXY_INSTALLER_SIGNING_PUBLIC_KEY=%GALAXY_INSTALLER_SIGNING_PUBLIC_KEY% --dart-define=GALAXY_INSTALLER_SIGNING_KEY_ID=%GALAXY_INSTALLER_SIGNING_KEY_ID%
if errorlevel 1 goto :flutter_failed
popd

echo.
echo %BLUE%  [04/04]%RESET% Packaging the self-contained installer...
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%PACKAGER%"
if errorlevel 1 goto :packaging_failed

echo.
echo %GREEN%  BUILD COMPLETE%RESET%
echo %DIM%  Output:%RESET% "%OUTPUT%"
echo.
pause
exit /b 0

:installer_missing
echo %RED%  ERROR:%RESET% Flutter installer project files were not found.
echo %DIM%  Repository detected:%RESET% "%REPO_ROOT%"
echo %DIM%  Expected Flutter project:%RESET% "%INSTALLER_DIR%\pubspec.yaml"
goto :failed

:flutter_failed
popd
echo %RED%  ERROR:%RESET% Flutter build step failed. Read the output above.
goto :failed

:packaging_failed
echo %RED%  ERROR:%RESET% One-file packaging failed. Read the output above.
goto :failed

:failed
echo.
pause
exit /b 1

param(
    [string]$PayloadDirectory,
    [string]$MainExecutable = 'galaxy_installer.exe',
    [string]$OutputPath,
    [string]$IconPath
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
if ([string]::IsNullOrWhiteSpace($PayloadDirectory)) {
    $PayloadDirectory = Join-Path $repoRoot '.installer\build\windows\x64\runner\Release'
}
if ([string]::IsNullOrWhiteSpace($OutputPath)) {
    $OutputPath = Join-Path $repoRoot 'releases\installers\windows\Galaxy Installer Windows x64.exe'
}
if ([string]::IsNullOrWhiteSpace($IconPath)) {
    $IconPath = Join-Path $repoRoot '.installer\windows\runner\resources\app_icon.ico'
}
if ($MainExecutable -ine 'galaxy_installer.exe') {
    throw 'This launcher is configured for the Galaxy Installer Flutter executable (galaxy_installer.exe).'
}

$payload = (Resolve-Path -LiteralPath $PayloadDirectory).Path
$mainPath = Join-Path $payload $MainExecutable
$flutterDll = Join-Path $payload 'flutter_windows.dll'
$dataDirectory = Join-Path $payload 'data'
if (-not (Test-Path -LiteralPath $mainPath -PathType Leaf)) {
    throw "Main Flutter executable was not found: $mainPath"
}
if (-not (Test-Path -LiteralPath $flutterDll -PathType Leaf) -or
    -not (Test-Path -LiteralPath $dataDirectory -PathType Container)) {
    throw 'The source is not a complete Flutter Windows release bundle (flutter_windows.dll or data/ is missing).'
}

$resolvedOutput = [System.IO.Path]::GetFullPath($OutputPath)
$resolvedIcon = (Resolve-Path -LiteralPath $IconPath).Path
$payloadPrefix = $payload.TrimEnd([System.IO.Path]::DirectorySeparatorChar, [System.IO.Path]::AltDirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
if ($resolvedOutput.StartsWith($payloadPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'The one-file output must be outside the Flutter payload folder.'
}

$programFilesX86 = [Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFilesX86)
if ([string]::IsNullOrWhiteSpace($programFilesX86)) {
    throw 'Windows did not provide the Program Files (x86) folder path.'
}
$vswhere = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere -PathType Leaf)) {
    throw 'Visual Studio C++ Build Tools are required to compile the Windows launcher.'
}
$vsInstall = (& $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1).Trim()
if ([string]::IsNullOrWhiteSpace($vsInstall)) {
    throw 'The x64 Visual Studio C++ toolchain was not found.'
}
$devCommand = Join-Path $vsInstall 'Common7\Tools\VsDevCmd.bat'
if (-not (Test-Path -LiteralPath $devCommand -PathType Leaf)) {
    throw "Visual Studio developer command file was not found: $devCommand"
}

$workRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('GalaxySingleFile-' + [guid]::NewGuid().ToString('N'))
$archivePath = Join-Path $workRoot 'payload.zip'
$stubPath = Join-Path $workRoot 'GalaxySingleFileLauncher.exe'
$resourceSource = Join-Path $workRoot 'launcher-icon.rc'
$resourceObject = Join-Path $workRoot 'launcher-icon.res'
$sourcePath = Join-Path $PSScriptRoot 'single-file-launcher\GalaxySingleFileLauncher.cpp'
$clientPubspec = Join-Path $repoRoot '.galaxy\client\pubspec.yaml'
$clientVersionLine = Select-String -LiteralPath $clientPubspec -Pattern '^version:\s*([0-9]+\.[0-9]+\.[0-9]+)(?:\+([0-9]+))?\s*$' | Select-Object -First 1
if (-not $clientVersionLine) { throw 'Could not read the Galaxy AI Agent version from .galaxy/client/pubspec.yaml.' }
$appVersion = $clientVersionLine.Matches[0].Groups[1].Value
$buildNumber = if ($clientVersionLine.Matches[0].Groups[2].Success) { $clientVersionLine.Matches[0].Groups[2].Value } else { '0' }
$versionNumbers = ($appVersion.Split('.') + @($buildNumber)) -join ','
$outputFileName = [System.IO.Path]::GetFileName($resolvedOutput)
try {
    New-Item -ItemType Directory -Path $workRoot -Force | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::CreateFromDirectory(
        $payload,
        $archivePath,
        [System.IO.Compression.CompressionLevel]::Optimal,
        $false
    )

    $rcIconPath = $resolvedIcon.Replace('\', '/')
    $resourceText = @"
IDI_APP_ICON ICON "$rcIconPath"

1 VERSIONINFO
 FILEVERSION $versionNumbers
 PRODUCTVERSION $versionNumbers
 FILEFLAGSMASK 0x3fL
 FILEFLAGS 0x0L
 FILEOS 0x00040004L
 FILETYPE 0x00000001L
 FILESUBTYPE 0x00000000L
BEGIN
    BLOCK "StringFileInfo"
    BEGIN
        BLOCK "040904B0"
        BEGIN
            VALUE "CompanyName", "Aurion Software Products", 0
            VALUE "FileDescription", "Galaxy AI Agent Windows Installer", 0
            VALUE "FileVersion", "$appVersion.$buildNumber", 0
            VALUE "InternalName", "GalaxyInstaller", 0
            VALUE "LegalCopyright", "Copyright (C) 2026 Aurion Software Products. All rights reserved.", 0
            VALUE "OriginalFilename", "$outputFileName", 0
            VALUE "ProductName", "Galaxy AI Agent Installer", 0
            VALUE "ProductVersion", "$appVersion", 0
            VALUE "Comments", "Installs Galaxy AI Agent for Windows.", 0
        END
    END
    BLOCK "VarFileInfo"
    BEGIN
        VALUE "Translation", 0x409, 1200
    END
END
"@
    [System.IO.File]::WriteAllText($resourceSource, $resourceText, [System.Text.Encoding]::ASCII)
    $command = '"' + $devCommand + '" -no_logo -arch=x64 -host_arch=x64 >nul && rc.exe /nologo /fo"' + $resourceObject + '" "' + $resourceSource + '" && cl.exe /nologo /std:c++17 /O2 /EHsc /DUNICODE /D_UNICODE "' + $sourcePath + '" "' + $resourceObject + '" /link /SUBSYSTEM:WINDOWS /OUT:"' + $stubPath + '" bcrypt.lib user32.lib'
    & cmd.exe /d /s /c $command
    if ($LASTEXITCODE -ne 0) {
        throw "The native launcher compile failed with exit code $LASTEXITCODE."
    }
    if (-not (Test-Path -LiteralPath $stubPath -PathType Leaf)) {
        throw 'The C++ toolchain did not produce the launcher executable.'
    }

    $outputDirectory = Split-Path -Parent $resolvedOutput
    New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
    $outputStream = [System.IO.File]::Open($resolvedOutput, [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    try {
        $stubStream = [System.IO.File]::OpenRead($stubPath)
        try { $stubStream.CopyTo($outputStream) } finally { $stubStream.Dispose() }
        $archiveStream = [System.IO.File]::OpenRead($archivePath)
        try { $archiveStream.CopyTo($outputStream) } finally { $archiveStream.Dispose() }
        $outputStream.Write([System.Text.Encoding]::ASCII.GetBytes('GALAXY1F'), 0, 8)
        $archiveLength = [System.IO.FileInfo]::new($archivePath).Length
        $lengthBytes = [System.BitConverter]::GetBytes([UInt64]$archiveLength)
        $outputStream.Write($lengthBytes, 0, $lengthBytes.Length)
        $outputStream.Flush($true)
    }
    finally {
        $outputStream.Dispose()
    }

    Write-Host "Created single-file bundle: $resolvedOutput" -ForegroundColor Cyan
    Write-Host 'The payload keeps its original folder layout and is extracted under LocalAppData before the unchanged Flutter installer starts.' -ForegroundColor DarkGray
}
finally {
    $tempRoot = [System.IO.Path]::GetFullPath([System.IO.Path]::GetTempPath()).TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
    $resolvedWork = [System.IO.Path]::GetFullPath($workRoot)
    if ($resolvedWork.StartsWith($tempRoot, [System.StringComparison]::OrdinalIgnoreCase) -and
        (Test-Path -LiteralPath $resolvedWork -PathType Container)) {
        Remove-Item -LiteralPath $resolvedWork -Recurse -Force
    }
}

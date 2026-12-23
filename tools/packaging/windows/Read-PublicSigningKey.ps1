$ErrorActionPreference = 'Stop'

if (-not [string]::IsNullOrWhiteSpace($env:GALAXY_INSTALLER_SIGNING_PUBLIC_KEY)) {
    $configuredValue = $env:GALAXY_INSTALLER_SIGNING_PUBLIC_KEY.Trim().Trim('"').Trim("'")
    if ($configuredValue -match '^[a-fA-F0-9]{64}$') {
        [Console]::Out.Write($configuredValue)
        exit 0
    }
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$configPaths = @(
    (Join-Path $repoRoot '.env'),
    (Join-Path $repoRoot '.installer\.env')
)
foreach ($configPath in $configPaths) {
    if (-not (Test-Path -LiteralPath $configPath -PathType Leaf)) { continue }
    foreach ($line in [System.IO.File]::ReadAllLines($configPath)) {
        $entry = $line.Trim().TrimStart([char]0xFEFF)
        if ($entry.Length -eq 0 -or $entry.StartsWith('#')) { continue }
        if ($entry.StartsWith('export ')) { $entry = $entry.Substring(7).Trim() }
        $separator = $entry.IndexOf('=')
        if ($separator -lt 1) { continue }
        $name = $entry.Substring(0, $separator).Trim()
        if ($name -cne 'GALAXY_INSTALLER_SIGNING_PUBLIC_KEY') { continue }
        $value = $entry.Substring($separator + 1).Trim().Trim('"').Trim("'")
        if ($value -notmatch '^[a-fA-F0-9]{64}$') { exit 2 }
        [Console]::Out.Write($value)
        exit 0
    }
}
exit 1

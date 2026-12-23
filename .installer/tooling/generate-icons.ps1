param(
    [string]$Source = (Join-Path $PSScriptRoot '../assets/brand/app_logo.png')
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$sourcePath = (Resolve-Path $Source).Path
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$macIconDirectory = Join-Path $projectRoot 'macos/Runner/Assets.xcassets/AppIcon.appiconset'
$windowsIconPath = Join-Path $projectRoot 'windows/runner/resources/app_icon.ico'
$linuxIconDirectory = Join-Path $projectRoot 'packaging/linux/icons/hicolor/512x512/apps'
$webIconDirectory = Join-Path $projectRoot 'web/icons'

function New-IconPng([int]$Size, [string]$Path) {
    $sourceImage = [System.Drawing.Image]::FromFile($sourcePath)
    $bitmap = [System.Drawing.Bitmap]::new(
        $Size,
        $Size,
        [System.Drawing.Imaging.PixelFormat]::Format32bppArgb
    )
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    try {
        $graphics.Clear([System.Drawing.Color]::Transparent)
        $graphics.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
        $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
        $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
        $graphics.DrawImage($sourceImage, [System.Drawing.Rectangle]::new(0, 0, $Size, $Size))
        $bitmap.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
    }
    finally {
        $graphics.Dispose()
        $bitmap.Dispose()
        $sourceImage.Dispose()
    }
}

foreach ($directory in @($macIconDirectory, $linuxIconDirectory, $webIconDirectory)) {
    New-Item -ItemType Directory -Force -Path $directory | Out-Null
}

foreach ($size in @(16, 32, 64, 128, 256, 512, 1024)) {
    New-IconPng $size (Join-Path $macIconDirectory "app_icon_$size.png")
}
New-IconPng 512 (Join-Path $linuxIconDirectory 'galaxy_installer.png')
New-IconPng 192 (Join-Path $webIconDirectory 'Icon-192.png')
New-IconPng 512 (Join-Path $webIconDirectory 'Icon-512.png')
New-IconPng 192 (Join-Path $webIconDirectory 'Icon-maskable-192.png')
New-IconPng 512 (Join-Path $webIconDirectory 'Icon-maskable-512.png')

$sizes = @(16, 24, 32, 48, 64, 128, 256)
$frames = @(
    foreach ($size in $sizes) {
        $memory = [System.IO.MemoryStream]::new()
        $sourceImage = [System.Drawing.Image]::FromFile($sourcePath)
        $bitmap = [System.Drawing.Bitmap]::new(
            $size,
            $size,
            [System.Drawing.Imaging.PixelFormat]::Format32bppArgb
        )
        $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
        try {
            $graphics.Clear([System.Drawing.Color]::Transparent)
            $graphics.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
            $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
            $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
            $graphics.DrawImage($sourceImage, [System.Drawing.Rectangle]::new(0, 0, $size, $size))
            $bitmap.Save($memory, [System.Drawing.Imaging.ImageFormat]::Png)
            ,@($size, $memory.ToArray())
        }
        finally {
            $graphics.Dispose()
            $bitmap.Dispose()
            $sourceImage.Dispose()
            $memory.Dispose()
        }
    }
)

$stream = [System.IO.File]::Create($windowsIconPath)
$writer = [System.IO.BinaryWriter]::new($stream)
try {
    $writer.Write([UInt16]0)
    $writer.Write([UInt16]1)
    $writer.Write([UInt16]$frames.Count)
    $offset = 6 + (16 * $frames.Count)
    foreach ($frame in $frames) {
        $size = [int]$frame[0]
        [byte]$dimension = if ($size -eq 256) { 0 } else { $size }
        $bytes = [byte[]]$frame[1]
        $writer.Write($dimension)
        $writer.Write($dimension)
        $writer.Write([byte]0)
        $writer.Write([byte]0)
        $writer.Write([UInt16]1)
        $writer.Write([UInt16]32)
        $writer.Write([UInt32]$bytes.Length)
        $writer.Write([UInt32]$offset)
        $offset += $bytes.Length
    }
    foreach ($frame in $frames) {
        $writer.Write([byte[]]$frame[1])
    }
}
finally {
    $writer.Dispose()
    $stream.Dispose()
}

Write-Output "Generated Galaxy icons from $sourcePath"

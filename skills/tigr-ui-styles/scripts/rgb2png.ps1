# Convert raw RGB screenshots (written by a Tigr headless render) to PNG.
# Usage: powershell -NoProfile -File rgb2png.ps1 -Dir work -Width 1200 -Height 760 [-Filter shot_*.rgb]
# Writes <name>.png next to each <name>.rgb.
param([string]$Dir = 'work', [int]$Width = 1200, [int]$Height = 760, [string]$Filter = '*.rgb')
Add-Type -AssemblyName System.Drawing
$Dir = (Resolve-Path $Dir).Path
foreach ($f in Get-ChildItem $Dir -Filter $Filter) {
    $b = [IO.File]::ReadAllBytes($f.FullName)
    if ($b.Length -ne $Width * $Height * 3) { "skip $($f.Name): $($b.Length) bytes, expected $($Width * $Height * 3)"; continue }
    $buf = New-Object byte[] ($Width * $Height * 4)
    $s = 0; $d = 0
    for ($i = 0; $i -lt $Width * $Height; $i++) { $buf[$d] = $b[$s + 2]; $buf[$d + 1] = $b[$s + 1]; $buf[$d + 2] = $b[$s]; $buf[$d + 3] = 255; $s += 3; $d += 4 }
    $bmp = New-Object Drawing.Bitmap $Width, $Height, ([Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $bd = $bmp.LockBits((New-Object Drawing.Rectangle 0, 0, $Width, $Height), 'WriteOnly', $bmp.PixelFormat)
    [Runtime.InteropServices.Marshal]::Copy($buf, 0, $bd.Scan0, $buf.Length)
    $bmp.UnlockBits($bd)
    $png = [IO.Path]::ChangeExtension($f.FullName, 'png')
    $bmp.Save($png); $bmp.Dispose()
    $png
}

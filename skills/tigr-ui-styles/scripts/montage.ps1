# Compose the .rgb files written by assets/style_preview.tg into one PNG.
# Usage: powershell -NoProfile -File montage.ps1 -Dir work [-Out work\montage.png] [-Width 380] [-Height 330] [-Columns 4]
# Files: <Dir>\prev_<style>_light.rgb and prev_<style>_dark.rgb (raw RGB, Width*Height*3 bytes).
param([string]$Dir = 'work', [string]$Out = '', [int]$Width = 380, [int]$Height = 330, [int]$Columns = 4)
Add-Type -AssemblyName System.Drawing
$Dir = (Resolve-Path $Dir).Path
if ($Out -eq '') { $Out = Join-Path $Dir 'montage.png' }
$names = @(Get-ChildItem $Dir -Filter 'prev_*_light.rgb' | ForEach-Object { $_.BaseName -replace '^prev_', '' -replace '_light$', '' } | Sort-Object)
if ($names.Count -eq 0) { throw "no prev_*_light.rgb in $Dir" }
$rows = [math]::Ceiling($names.Count / $Columns) * 2
$tw = $Width * $Columns; $th = $Height * $rows
$buf = New-Object byte[] ($tw * $th * 4)
for ($n = 0; $n -lt $names.Count; $n++) {
    for ($k = 0; $k -lt 2; $k++) {
        $tag = @('light', 'dark')[$k]
        $file = Join-Path $Dir ("prev_{0}_{1}.rgb" -f $names[$n], $tag)
        $b = [IO.File]::ReadAllBytes($file)
        if ($b.Length -ne $Width * $Height * 3) { throw "$file has $($b.Length) bytes, expected $($Width * $Height * 3)" }
        $ox = ($n % $Columns) * $Width
        $oy = ([math]::Floor($n / $Columns) * 2 + $k) * $Height
        for ($y = 0; $y -lt $Height; $y++) {
            $src = $y * $Width * 3; $dst = (($oy + $y) * $tw + $ox) * 4
            for ($x = 0; $x -lt $Width; $x++) {
                $buf[$dst] = $b[$src + 2]; $buf[$dst + 1] = $b[$src + 1]; $buf[$dst + 2] = $b[$src]; $buf[$dst + 3] = 255
                $src += 3; $dst += 4
            }
        }
    }
}
$bmp = New-Object Drawing.Bitmap $tw, $th, ([Drawing.Imaging.PixelFormat]::Format32bppArgb)
$bd = $bmp.LockBits((New-Object Drawing.Rectangle 0, 0, $tw, $th), 'WriteOnly', $bmp.PixelFormat)
[Runtime.InteropServices.Marshal]::Copy($buf, 0, $bd.Scan0, $buf.Length)
$bmp.UnlockBits($bd); $bmp.Save($Out); $bmp.Dispose()
"$Out ($($names -join ', '); each style: light row, dark row)"

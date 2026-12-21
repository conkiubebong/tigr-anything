param([string]$Builder = (Join-Path $PSScriptRoot '../build_catalog.ps1'))
$ErrorActionPreference = 'Stop'
$work = Join-Path ([IO.Path]::GetTempPath()) ('tigr-catalog-scope-' + [guid]::NewGuid().ToString('N'))
$root = Join-Path $work 'repos'
$out = Join-Path $work 'catalog'
New-Item -ItemType Directory -Path $root, $out | Out-Null
$utf8 = New-Object Text.UTF8Encoding $false
function Write-Module([string]$Name, [string]$Version) {
    $folder = Join-Path $root $Name
    New-Item -ItemType Directory -Force (Join-Path $folder $Name) | Out-Null
    $metadata = [ordered]@{
        name = $Name; latest = $Version; domain = 'fixture'; summary = $Name
        use_when = 'catalog regression'; keywords = @('fixture'); description = $Name
        imports = @($Name); verified_targets = @('linux-x64')
        versions = @{}
    }
    [IO.File]::WriteAllText((Join-Path $folder 'update.json'), ($metadata | ConvertTo-Json -Depth 6), $utf8)
    [IO.File]::WriteAllText((Join-Path $folder "$Name/__init__.tg"), "def answer() -> int:`n    return 42`n", $utf8)
}
Write-Module tigr_first v1.0.0
Write-Module tigr_other v3.0.0
& $Builder -Root $root -Out $out
$before = @([IO.File]::ReadAllText((Join-Path $out 'catalog.json')) | ConvertFrom-Json)
$legacy = $before | Where-Object name -eq tigr_other | ConvertTo-Json -Depth 6 | ConvertFrom-Json
$legacy.latest = 'v2.0.0'
$before += $legacy
[IO.File]::WriteAllText((Join-Path $out 'catalog.json'), (ConvertTo-Json -InputObject $before -Depth 6), $utf8)
$other = @($before | Where-Object name -eq tigr_other) | ConvertTo-Json -Depth 6 -Compress
Write-Module tigr_first v2.0.0
Write-Module tigr_other v0.0.1
& $Builder -Root $root -Out $out -Only tigr_first
$after = @([IO.File]::ReadAllText((Join-Path $out 'catalog.json')) | ConvertFrom-Json)
if ($after.Count -ne 3 -or ($after | Where-Object name -eq tigr_first).latest -ne 'v2.0.0') { throw 'selected release was not updated' }
if ((@($after | Where-Object name -eq tigr_other) | ConvertTo-Json -Depth 6 -Compress) -cne $other) { throw 'unselected entries changed order or content' }
if (([IO.File]::ReadAllText((Join-Path $out 'CATALOG.md'))) -notmatch 'tigr_other v3\.0\.0') { throw 'Markdown lost preserved entry' }
$snapshot = [IO.File]::ReadAllText((Join-Path $out 'catalog.json'))
foreach ($selection in @(@('tigr_absent'), @('tigr_first', 'tigr_first'), @('../outside'))) {
    $rejected = $false
    try { & $Builder -Root $root -Out $out -Only $selection }
    catch { $rejected = $true }
    if (-not $rejected) { throw 'invalid selection was accepted' }
    if ([IO.File]::ReadAllText((Join-Path $out 'catalog.json')) -cne $snapshot) { throw 'rejected build changed output' }
}
& $Builder -Root $root -Out $out -Only tigr_first -Check
if ($LASTEXITCODE -ne 0) { throw 'scoped metadata check failed' }
Write-Output "CATALOG-SCOPE-PASS artifacts=$work"

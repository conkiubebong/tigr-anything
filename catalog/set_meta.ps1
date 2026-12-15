# Writes summary, domain, use_when and keywords into each module's update.json.
#
#   powershell -NoProfile -File catalog\set_meta.ps1 -Meta meta-A.json,meta-B.json [-Root E:\github]
#
# Meta file shape: { "tigr_x": { "domain": "...", "summary": "...", "use_when": "...", "keywords": ["..."] } }
# The fields go right after "description"; the rest of update.json is left byte for byte as it was.
# A module that already has the fields is skipped unless -Force is given.
param([Parameter(Mandatory)][string[]]$Meta, [string]$Root = 'E:\github', [switch]$Force)

$ErrorActionPreference = 'Stop'
$utf8 = New-Object Text.UTF8Encoding $false
$domains = 'compression,crypto,encoding,text,data-formats,database,networking,http-web,security-auth,system-os,filesystem,ui-desktop,android-device,image,video-audio,math-data,concurrency-utils,observability,testing-dev,vision' -split ','

function Json([string]$s) { (ConvertTo-Json $s -Compress) }

$Meta = @($Meta | ForEach-Object { $_ -split ',' })
$all = @{}
foreach ($m in $Meta) { $o = [IO.File]::ReadAllText($m) | ConvertFrom-Json; foreach ($p in $o.PSObject.Properties) { $all[$p.Name] = $p.Value } }

$done = 0
foreach ($name in ($all.Keys | Sort-Object)) {
    $v = $all[$name]
    if ($domains -notcontains $v.domain) { "SKIP $name : unknown domain '$($v.domain)'"; continue }
    if (-not $v.summary -or -not $v.use_when -or @($v.keywords).Count -eq 0) { "SKIP $name : incomplete"; continue }
    $path = Join-Path $Root "$name\update.json"
    if (-not (Test-Path $path)) { "SKIP $name : no update.json"; continue }
    $text = [IO.File]::ReadAllText($path)
    $has = $text -match '"summary"\s*:'
    if ($has -and -not $Force) { continue }
    if ($has) { $text = [regex]::Replace($text, '(?m)^  "(summary|domain|use_when)": .*\r?\n', ''); $text = [regex]::Replace($text, '(?ms)^  "keywords": \[.*?\],\r?\n', '') }
    $nl = if ($text -match "`r`n") { "`r`n" } else { "`n" }
    $kw = (@($v.keywords) | ForEach-Object { Json ([string]$_) }) -join ', '
    $block = '  "summary": ' + (Json $v.summary) + ",$nl" + '  "domain": ' + (Json $v.domain) + ",$nl" + '  "use_when": ' + (Json $v.use_when) + ",$nl" + '  "keywords": [' + $kw + "],$nl"
    $new = [regex]::Replace($text, '(?m)^(  "description": .*\r?\n)', { param($mm) $mm.Groups[1].Value + $block }, 1)
    if ($new -eq $text) { "SKIP $name : no description line"; continue }
    $null = $new | ConvertFrom-Json   # must still parse
    [IO.File]::WriteAllText($path, $new, $utf8)
    $done++
}
"updated $done update.json files"

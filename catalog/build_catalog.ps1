# Builds CATALOG.md and catalog.json: one entry per tigr_* module, read from the module repos.
#
#   powershell -NoProfile -File catalog\build_catalog.ps1 [-Root E:\github] [-Only tigr_http] [-Check]
#
# Sources, per module repo:  update.json (name, description, summary, domain, keywords, use_when,
# imports, latest, dependencies of the latest version, verified_targets)  and the public API found in
# the main import's __init__.tg ("from X import a, b", top-level def and class).
# -Check prints the modules that lack summary, domain, keywords or use_when and exits 1 if any do.
# -Only replaces named modules in the existing output catalog, preserving every other entry.
# Use it when only the selected local checkouts have been reconciled with verified releases.
param([string]$Root = 'E:\github', [string]$Out = $PSScriptRoot, [string[]]$Only = @(), [switch]$Check)

$ErrorActionPreference = 'Stop'
$utf8 = New-Object Text.UTF8Encoding $false

function Get-Api([string]$Folder, [string]$Main) {
    $init = Join-Path $Folder "$Main\__init__.tg"
    if (-not (Test-Path $init)) { return @() }
    $names = New-Object System.Collections.Generic.List[string]
    foreach ($line in [IO.File]::ReadAllLines($init)) {
        if ($line -match '^from\s+\S+\s+import\s+(.+)$') {
            foreach ($n in ($Matches[1] -split ',')) { $n = ($n -split '\s+as\s+')[-1].Trim(); if ($n -and $n -ne '*' -and -not $n.StartsWith('_')) { $names.Add($n) } }
        } elseif ($line -match '^(?:def|class)\s+([A-Za-z][A-Za-z0-9_]*)') {
            $names.Add($Matches[1])
        }
    }
    return @($names | Select-Object -Unique)
}

$entries = New-Object System.Collections.Generic.List[object]
$selected = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
foreach ($name in $Only) {
    if ($name -cnotmatch '^tigr_[a-z0-9_]+$' -or -not $selected.Add($name)) { throw "Invalid or duplicate module selection: $name" }
}
if ($selected.Count -gt 0) {
    $baseline = Join-Path $Out 'catalog.json'
    if (-not (Test-Path -LiteralPath $baseline -PathType Leaf)) { throw '-Only requires an existing output catalog.json' }
    # assigned first: Windows PowerShell 5.1 hands @( ... | ConvertFrom-Json) over as one item
    $old = [IO.File]::ReadAllText($baseline) | ConvertFrom-Json
    foreach ($entry in @($old)) {
        if (-not $selected.Contains([string]$entry.name)) { $entries.Add($entry) }
    }
}
$found = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
foreach ($dir in Get-ChildItem $Root -Directory -Filter 'tigr_*' | Sort-Object Name) {
    if ($selected.Count -gt 0 -and -not $selected.Contains($dir.Name)) { continue }
    $uj = Join-Path $dir.FullName 'update.json'
    if (-not (Test-Path $uj)) { continue }
    $u = [IO.File]::ReadAllText($uj) | ConvertFrom-Json
    if ($selected.Count -gt 0 -and $u.name -cne $dir.Name) { throw "Module name differs from its folder: $($dir.Name)" }
    [void]$found.Add($dir.Name)
    $main = @($u.imports)[0]
    $latest = [string]$u.latest
    $deps = @()
    if ($latest -and $u.versions.$latest -and $u.versions.$latest.dependencies) {
        $deps = @($u.versions.$latest.dependencies.PSObject.Properties | ForEach-Object { $_.Name -replace '^tigr-', 'tigr_' } | Sort-Object)
    }
    $api = @(Get-Api $dir.FullName $main)
    $entries.Add([ordered]@{
        name = $u.name; latest = $latest; domain = [string]$u.domain; summary = [string]$u.summary
        use_when = [string]$u.use_when; keywords = @($u.keywords | Where-Object { $_ }); description = [string]$u.description
        import = $main; imports = @($u.imports); install = "daomai install $($u.name)"
        dependencies = $deps; verified_targets = @($u.verified_targets)
        api = $api; docs = "https://github.com/conkiubebong/$($u.name)/tree/main/$main/docs"
    })
}
foreach ($name in $selected) {
    if (-not $found.Contains($name)) { throw "Selected module has no update.json: $name" }
}
# Preserve the order of legacy duplicate names on Windows PowerShell too,
# whose Sort-Object has no -Stable switch.
$indexed = @(for ($i = 0; $i -lt $entries.Count; $i++) {
    [pscustomobject]@{ Value = $entries[$i]; SortName = [string]$entries[$i].name; Sequence = $i }
})
$entries = @($indexed | Sort-Object SortName, Sequence | ForEach-Object { $_.Value })

if ($Check) {
    $bad = 0
    foreach ($e in $entries) {
        $miss = @(); foreach ($k in 'summary', 'domain', 'use_when') { if (-not $e.$k) { $miss += $k } }; if (-not $e.keywords -or $e.keywords.Count -eq 0) { $miss += 'keywords' }
        if ($miss) { "$($e.name): missing $($miss -join ', ')"; $bad++ }
    }
    "$($entries.Count) modules, $bad incomplete"
    if ($bad) { exit 1 } else { exit 0 }
}

[IO.File]::WriteAllText((Join-Path $Out 'catalog.json'), ((ConvertTo-Json -InputObject @($entries) -Depth 6) + "`n"), $utf8)

$md = New-Object System.Text.StringBuilder
[void]$md.AppendLine('# Tigr module catalog')
[void]$md.AppendLine()
[void]$md.AppendLine('Generated by `catalog/build_catalog.ps1` from each module repo; do not edit by hand.')
[void]$md.AppendLine('Before writing a feature, find the domain below, then `daomai install tigr_<name>` and read its `docs/`.')
[void]$md.AppendLine('Machine-readable copy: `catalog.json` (same entries, with the full API list).')
[void]$md.AppendLine()
[void]$md.AppendLine("$($entries.Count) modules.")
[void]$md.AppendLine()
$groups = $entries | Group-Object { if ($_.domain) { $_.domain } else { 'uncategorised' } } | Sort-Object Name
[void]$md.AppendLine('## Domains')
[void]$md.AppendLine()
foreach ($g in $groups) { [void]$md.AppendLine("- [$($g.Name)](#$(($g.Name -replace '[^a-z0-9]+','-').Trim('-'))) ($($g.Count)): $((($g.Group | ForEach-Object { $_.name }) -join ', '))") }
[void]$md.AppendLine()
foreach ($g in $groups) {
    [void]$md.AppendLine("## $($g.Name)")
    [void]$md.AppendLine()
    foreach ($e in $g.Group) {
        [void]$md.AppendLine("### $($e.name) $($e.latest)")
        [void]$md.AppendLine()
        $sum = if ($e.summary) { $e.summary } else { $e.description }
        [void]$md.AppendLine($sum)
        if ($e.use_when) { [void]$md.AppendLine(); [void]$md.AppendLine("- **Use when:** $($e.use_when)") }
        [void]$md.AppendLine("- **Install:** ``$($e.install)``; **import:** ``from $($e.import) import ...``")
        if ($e.keywords.Count) { [void]$md.AppendLine("- **Keywords:** $($e.keywords -join ', ')") }
        if ($e.dependencies.Count) { [void]$md.AppendLine("- **Needs:** $($e.dependencies -join ', ')") }
        if ($e.verified_targets.Count) { [void]$md.AppendLine("- **Platforms:** $($e.verified_targets -join ', ')") }
        if ($e.api.Count) {
            $shown = @($e.api | Select-Object -First 24); $more = $e.api.Count - $shown.Count
            [void]$md.AppendLine("- **API:** " + (($shown | ForEach-Object { "``$_``" }) -join ', ') + $(if ($more -gt 0) { ", and $more more (see catalog.json)" } else { '' }))
        }
        [void]$md.AppendLine("- **Docs:** $($e.docs)")
        [void]$md.AppendLine()
    }
}
[IO.File]::WriteAllText((Join-Path $Out 'CATALOG.md'), $md.ToString(), $utf8)
"wrote $($entries.Count) modules"
exit 0

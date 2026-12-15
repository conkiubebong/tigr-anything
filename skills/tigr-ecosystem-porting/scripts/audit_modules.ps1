# Check the tigr_* (and old tigr-*) module repositories against the module standard (read only).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File audit_modules.ps1 [-Skip tigr-anything,...] [-Only tigr-json,...] [-NoNetwork] [-Report FILE]
#
# Standard: skill tigr-module-layout and docs/modules.md of the Tigr repository. The main folder is named after
# the module (tigr-/tigr_ dropped, - becomes _; tigr_<name> where the bare name is taken) and holds __init__.tg,
# LICENSE*, MODULE_MAP.md and docs/README.md, as pack-module.ps1 expects. Git worktrees are not modules.
# Output: one line per problem ("repo  rule  detail"), then a summary per rule.

param([string[]]$Skip = @('tigr-anything'), [string[]]$Only = @(), [switch]$NoNetwork, [string]$Report = '')

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Workspace = if ($env:TIGR_WORKSPACE) { $env:TIGR_WORKSPACE } else { 'E:\github' }
$Git = if ($env:GIT) { $env:GIT } elseif (Test-Path 'e:\github\Tigr\work\git\cmd\git.exe') { 'e:\github\Tigr\work\git\cmd\git.exe' } else { 'git' }
$Owner = 'conkiubebong'
$Problems = New-Object Collections.Generic.List[object]
function Add-Problem($Repo, $Rule, $Detail) { $Problems.Add([pscustomobject]@{ Repo = $Repo; Rule = $Rule; Detail = $Detail }) }
function Invoke-Git($Folder, [string[]]$Arguments) { $ErrorActionPreference = 'Continue'; $o = & $Git -C $Folder -c core.autocrlf=false @Arguments 2>$null; if ($o -is [array]) { $o -join "`n" } else { [string]$o } }

# A .git file (not a folder) marks a worktree of another repository, such as a compiler checkout.
$modules = @(Get-ChildItem $Workspace -Directory | Where-Object { $_.Name -match '^tigr[-_]' -and -not (Test-Path (Join-Path $_.FullName '.git') -PathType Leaf) } | Sort-Object Name)
$folders = @($modules | Where-Object { $Skip -notcontains $_.Name -and ($Only.Count -eq 0 -or $Only -contains $_.Name) })

# Import name -> module, to infer the dependencies each module must declare. Built from every module, so that
# -Only reports the same dependency problems as a full run.
$importOwner = @{}
foreach ($f in $modules) {
    $u = Join-Path $f.FullName 'update.json'
    if (Test-Path $u) { try { foreach ($i in @((Get-Content $u -Raw -Encoding UTF8 | ConvertFrom-Json).imports)) { if (-not $importOwner.ContainsKey($i)) { $importOwner[$i] = $f.Name } } } catch {} }
}

$gitignoreLines = 'work/', 'planning/', '__tgcache__/', '*.exe', '*.zip'
$forbidden = '^(work|planning|__tgcache__|__pycache__)/|\.(exe|zip|pyc|jks|pass|key|pem|pfx|keystore)$|(^|/)\.env'

foreach ($f in $folders) {
    $n = $f.Name; $d = $f.FullName
    if (-not (Test-Path "$d\.git")) { Add-Problem $n 'repo' 'not a git repository'; continue }
    $tracked = @((Invoke-Git $d @('ls-files')) -split "`n" | Where-Object { $_ })

    # Common files
    foreach ($required in 'README.md', '.gitignore') { if ($tracked -notcontains $required) { Add-Problem $n 'common-files' "$required is not tracked" } }
    if (-not ($tracked | Where-Object { $_ -like 'tests/*' -and $_ -notlike '*.gitkeep' })) { Add-Problem $n 'tests' 'no test file under tests/' }
    if ($tracked -notcontains 'update.json') { Add-Problem $n 'update-json' 'update.json is not tracked (daomai install cannot fetch it)' }

    # .gitignore
    if ($tracked -contains '.gitignore') {
        $ignore = @((Get-Content "$d\.gitignore") | ForEach-Object { $_.Trim() })
        $missing = @($gitignoreLines | Where-Object { $ignore -notcontains $_ -and $ignore -notcontains ('/' + $_) })
        if ($missing.Count -gt 0) { Add-Problem $n 'gitignore' ("missing: " + ($missing -join ' ')) }
    }

    # Files that must not be in git
    $bad = @($tracked | Where-Object { $_ -match $forbidden })
    if ($bad.Count -gt 0) { Add-Problem $n 'tracked-files' ("not for git: " + (($bad | Select-Object -First 4) -join ', ') + $(if ($bad.Count -gt 4) { " (+$($bad.Count - 4) more)" })) }

    # Layout: a flat entry or a package folder, not both for one name
    $rootTg = @($tracked | Where-Object { $_ -match '^[^/]+\.tg$' })
    $packages = @($tracked | Where-Object { $_ -match '^([^/]+)/__init__\.tg$' } | ForEach-Object { ($_ -split '/')[0] })
    if ($rootTg.Count -eq 0 -and $packages.Count -eq 0) { Add-Problem $n 'layout' 'no .tg entry at the root and no package folder with __init__.tg' }
    foreach ($p in $packages) { if ($tracked -contains "$p.tg") { Add-Problem $n 'layout' "both $p.tg and $p/__init__.tg exist (ship one)" } }

    # Main folder (same rule as pack-module.ps1); only secondary imports may sit at the root.
    $declaredImports = @()
    if (Test-Path "$d\update.json") { try { $declaredImports = @((Get-Content "$d\update.json" -Raw -Encoding UTF8 | ConvertFrom-Json).imports) } catch {} }
    $short = ($n -replace '^tigr[-_]', '') -replace '-', '_'
    $candidates = @(@($short, "tigr_$short") | Where-Object { $tracked -contains "$_/__init__.tg" })
    # The bare name wins: an old tigr_<name>/ entry may stay beside it for existing consumers.
    $main = $candidates | Select-Object -First 1
    if ($main -and $declaredImports -notcontains $main) { Add-Problem $n 'main-import' "$main/ exists but '$main' is not in update.json imports" }
    $stray = @($rootTg | Where-Object { $declaredImports -notcontains [IO.Path]::GetFileNameWithoutExtension($_) })
    if ($stray.Count -gt 0) { Add-Problem $n 'layout' ("source at the root that is not an import: " + (($stray | Select-Object -First 4) -join ', ')) }
    $licenses = @($tracked | Where-Object { $_ -match '(^|/)LICENSE[^/]*$' })
    $maps = @($tracked | Where-Object { $_ -match '(^|/)MODULE_MAP\.md$' })
    if ($licenses.Count -eq 0) { Add-Problem $n 'common-files' 'no LICENSE file is tracked' }
    if ($maps.Count -eq 0) { Add-Problem $n 'common-files' 'no MODULE_MAP.md is tracked' }
    if (-not $main) {
        Add-Problem $n 'layout' "no main folder: expected $short/__init__.tg with '$short' in imports (or tigr_$short)"
    } else {
        if ($licenses.Count -gt 0 -and -not ($tracked | Where-Object { $_ -like "$main/LICENSE*" })) { Add-Problem $n 'layout' "$main/ has no LICENSE" }
        if ($maps.Count -gt 0 -and $tracked -notcontains "$main/MODULE_MAP.md") { Add-Problem $n 'layout' "$main/ has no MODULE_MAP.md" }
        if ($tracked -notcontains "$main/docs/README.md") { Add-Problem $n 'layout' "$main/docs/README.md is missing" }
        $atRoot = @($tracked | Where-Object { $_ -match '^(LICENSE[^/]*|MODULE_MAP\.md)$' })
        if ($atRoot.Count -gt 0) { Add-Problem $n 'layout' ("belongs in $main/, not at the root: " + ($atRoot -join ', ')) }
    }

    # update.json
    $update = $null
    if (Test-Path "$d\update.json") {
        try { $update = Get-Content "$d\update.json" -Raw -Encoding UTF8 | ConvertFrom-Json } catch { Add-Problem $n 'update-json' 'update.json is not valid JSON' }
    }
    $status = Invoke-Git $d @('status', '--porcelain')
    if ($status) { Add-Problem $n 'git-state' ("uncommitted changes: " + (@($status -split "`n").Count) + " paths") }
    $branch = Invoke-Git $d @('rev-parse', '--abbrev-ref', 'HEAD')
    $ahead = Invoke-Git $d @('rev-list', '--count', 'origin/main..HEAD')
    $behind = Invoke-Git $d @('rev-list', '--count', 'HEAD..origin/main')
    if ($ahead -and [int]$ahead -gt 0) { Add-Problem $n 'git-state' "$ahead commits are not pushed" }
    if ($behind -and [int]$behind -gt 0) { Add-Problem $n 'git-state' "$behind commits behind origin/main" }
    if ($branch -ne 'main') { Add-Problem $n 'git-state' "branch is $branch, not main" }
    if (-not $update) { continue }

    if ($update.name -ne $n) { Add-Problem $n 'update-json' "name is '$($update.name)'" }
    if (-not $update.description) { Add-Problem $n 'update-json' 'description is empty' }
    $imports = @($update.imports)
    if ($imports.Count -eq 0) { Add-Problem $n 'update-json' 'imports is empty' }
    foreach ($i in $imports) {
        if ($tracked -notcontains "$i.tg" -and $tracked -notcontains "$i/__init__.tg") { Add-Problem $n 'import-entry' "import '$i' has neither $i.tg nor $i/__init__.tg" }
    }
    if (-not $update.latest) { Add-Problem $n 'release' 'no latest version (never released)'; continue }
    $latest = [string]$update.latest
    $entry = $update.versions.$latest
    if (-not $entry) { Add-Problem $n 'update-json' "versions has no entry for latest $latest"; continue }
    foreach ($field in 'url', 'sha256', 'date') { if (-not $entry.$field) { Add-Problem $n 'update-json' "$latest has no $field" } }
    if ($null -eq $entry.dependencies) { Add-Problem $n 'update-json' "$latest has no dependencies object" }
    if (@($update.verified_targets).Count -eq 0) { Add-Problem $n 'update-json' 'verified_targets is empty' }
    $expectedUrl = "https://github.com/$Owner/$n/releases/download/$latest/$n-$latest.zip"
    if ($entry.url -and $entry.url -ne $expectedUrl) { Add-Problem $n 'update-json' "url is not $expectedUrl" }
    if (-not (Invoke-Git $d @('tag', '--list', $latest))) { Add-Problem $n 'release' "tag $latest does not exist locally" }

    # Dependencies the sources import, found among the other modules' import names
    $own = @($rootTg | ForEach-Object { [IO.Path]::GetFileNameWithoutExtension($_) }) + $packages
    $used = New-Object Collections.Generic.HashSet[string]
    foreach ($file in $tracked | Where-Object { $_ -like '*.tg' -and $_ -notlike 'tests/*' -and $_ -notlike 'examples/*' -and $_ -notlike 'planning/*' }) {
        $text = Get-Content "$d\$file" -Raw -ErrorAction SilentlyContinue
        if ($text) { foreach ($m in [regex]::Matches($text, '(?m)^\s*(?:from|import)\s+([A-Za-z_]\w*)')) { [void]$used.Add($m.Groups[1].Value) } }
    }
    $declared = @(); if ($entry.dependencies) { $declared = @($entry.dependencies.PSObject.Properties | ForEach-Object { $_.Name }) }
    $needed = @($used | Where-Object { $own -notcontains $_ -and $importOwner.ContainsKey($_) -and $importOwner[$_] -ne $n } | ForEach-Object { $importOwner[$_] } | Sort-Object -Unique)
    $undeclared = @($needed | Where-Object { $declared -notcontains $_ })
    if ($undeclared.Count -gt 0) { Add-Problem $n 'dependencies' ("imported but not declared in $latest : " + ($undeclared -join ', ')) }
    $unused = @($declared | Where-Object { $needed -notcontains $_ })
    if ($unused.Count -gt 0) { Add-Problem $n 'dependencies' ("declared but no import found: " + ($unused -join ', ')) }

    # The published ZIP
    if (-not $NoNetwork -and $entry.url) {
        $tmp = Join-Path ([IO.Path]::GetTempPath()) ("audit-$n.zip")
        try {
            Invoke-WebRequest -UseBasicParsing $entry.url -OutFile $tmp -Headers @{ 'User-Agent' = 'tigr-audit' }
            $digest = (Get-FileHash $tmp -Algorithm SHA256).Hash.ToLower()
            if ($digest -ne $entry.sha256) { Add-Problem $n 'release-zip' "sha256 of the published ZIP differs from update.json" }
            $zip = [IO.Compression.ZipFile]::OpenRead($tmp)
            try {
                $names = @($zip.Entries | Where-Object { -not $_.FullName.EndsWith('/') } | ForEach-Object { $_.FullName })
                $stored = @($zip.Entries | Where-Object { -not $_.FullName.EndsWith('/') -and $_.CompressedLength -ne $_.Length })
                if ($stored.Count -gt 0) { Add-Problem $n 'release-zip' 'entries are compressed (DaoMai reads stored entries only)' }
                foreach ($required in 'README.md') { if ($names -notcontains $required) { Add-Problem $n 'release-zip' "$required missing at the ZIP root" } }
                if (-not ($names | Where-Object { $_ -like 'LICENSE*' })) { Add-Problem $n 'release-zip' 'no LICENSE at the ZIP root' }
                foreach ($i in $imports) { if ($names -notcontains "$i.tg" -and $names -notcontains "$i/__init__.tg") { Add-Problem $n 'release-zip' "import '$i' has no entry file in the ZIP" } }
                $junk = @($names | Where-Object { $_ -match '^(tests|planning|work)/|^update\.json$' })
                if ($junk.Count -gt 0) { Add-Problem $n 'release-zip' ("contains " + (($junk | Select-Object -First 3) -join ', ')) }
            } finally { $zip.Dispose() }
        } catch { Add-Problem $n 'release-zip' ("cannot download or read it: " + $_.Exception.Message.Split("`n")[0]) }
        finally { Remove-Item $tmp -Force -ErrorAction SilentlyContinue }
    }
}

# Repositories on GitHub with no local folder (and the reverse)
if (-not $NoNetwork -and $Only.Count -eq 0) {
    $remote = @(); $page = 1
    do { $batch = Invoke-RestMethod "https://api.github.com/users/$Owner/repos?per_page=100&page=$page" -Headers @{ 'User-Agent' = 'tigr-audit' }; $count = 0; foreach ($item in $batch) { $remote += $item; $count++ }; $page++ } while ($count -eq 100)
    $local = @(Get-ChildItem $Workspace -Directory | Where-Object { $_.Name -match '^tigr[-_]' } | ForEach-Object { $_.Name })
    foreach ($r in $remote | Where-Object { $_.name -match '^tigr[-_]' -and $Skip -notcontains $_.name }) { if ($local -notcontains $r.name) { Add-Problem $r.name 'repo' 'on GitHub but not cloned in the workspace' } }
}

$lines = @($Problems | ForEach-Object { "{0,-22} {1,-14} {2}" -f $_.Repo, $_.Rule, $_.Detail })
$summary = @("", "Checked $($folders.Count) repositories; $(@($Problems | Select-Object -ExpandProperty Repo -Unique).Count) have at least one problem.", "") +
    @($Problems | Group-Object Rule | Sort-Object Count -Descending | ForEach-Object { "{0,-14} {1} repositories" -f $_.Name, @($_.Group | Select-Object -ExpandProperty Repo -Unique).Count })
$all = $lines + $summary
if ($Report) { [IO.File]::WriteAllLines($Report, $all, (New-Object Text.UTF8Encoding $false)) }
$all

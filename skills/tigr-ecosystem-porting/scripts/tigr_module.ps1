# Create, check and release tigr_* module repositories for the conkiubebong ecosystem.
#
#   tigr_module.ps1 search WORD
#   tigr_module.ps1 claim NAME --owner WHO --purpose TEXT
#   tigr_module.ps1 create NAME --owner WHO --description TEXT --import NAME [--upstream TEXT] [--upstream-license FILE] [--private]
#   tigr_module.ps1 release NAME --version X.Y.Z --verified windows-x64[,linux-x64] [--dependency tigr_x=vA.B.C] [--owner WHO]
#   tigr_module.ps1 adopt OLDNAME NEWNAME --owner WHO --description TEXT --import NAME   (rename an empty unused repository into a new module)
#   tigr_module.ps1 publish-pending [--delay 120] [--limit N]   (create the GitHub repositories of local modules, one every --delay seconds, and push)
#   tigr_module.ps1 info NAME
#
# Run it as:  powershell -NoProfile -File tigr_module.ps1 <command> ...
# The GitHub token comes from the git credential helper and is never printed.
# Exit status: 0 success, 1 refused or failed.

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Owner = 'conkiubebong'
$Workspace = if ($env:TIGR_WORKSPACE) { $env:TIGR_WORKSPACE } else { 'E:\github' }
$Claims = Join-Path $Workspace '.tigr-claims'
$GitDesktop = @(Get-ChildItem "$env:LOCALAPPDATA\GitHubDesktop\app-*\resources\app\git\cmd\git.exe" -ErrorAction SilentlyContinue | Sort-Object FullName | Select-Object -Last 1)
$Git = if ($env:GIT) { $env:GIT } elseif ($GitDesktop.Count) { $GitDesktop[0].FullName } else { 'git' }
$Daomai = if ($env:DAOMAI) { $env:DAOMAI } else { 'daomai' }
$Template = Join-Path $Workspace 'tigr_base64'
$Pack = if ($env:TIGR_PACK) { $env:TIGR_PACK } else { 'e:\github\Tigr\module\ci\pack-module.ps1' }
$Utf8 = New-Object Text.UTF8Encoding $false

function Stop-Refused([string]$Message) { throw [InvalidOperationException]("refused: $Message") }

function Quote-Argument([string]$Text) {
    if ($Text -ne '' -and $Text -notmatch '[\s"]') { return $Text }
    $result = '"'; $slashes = 0
    foreach ($character in $Text.ToCharArray()) {
        if ($character -eq '\') { $slashes++; continue }
        if ($character -eq '"') { $result += ('\' * ($slashes * 2 + 1)) + '"' } else { $result += ('\' * $slashes) + $character }
        $slashes = 0
    }
    return $result + ('\' * ($slashes * 2)) + '"'
}

function Invoke-Native([string]$Program, [string[]]$Arguments, [string]$Directory = '', [string]$Stdin = '', [hashtable]$Environment = @{}) {
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $Program
    $info.Arguments = ($Arguments | ForEach-Object { Quote-Argument $_ }) -join ' '
    $info.UseShellExecute = $false
    $info.RedirectStandardOutput = $true; $info.RedirectStandardError = $true; $info.RedirectStandardInput = $true
    $info.StandardOutputEncoding = $Utf8; $info.StandardErrorEncoding = $Utf8
    if ($Directory) { $info.WorkingDirectory = $Directory }
    foreach ($key in $Environment.Keys) { $info.EnvironmentVariables[$key] = $Environment[$key] }
    $process = [Diagnostics.Process]::Start($info)
    # Raw bytes: the text writer would put a byte order mark in front of the data.
    $bytes = $Utf8.GetBytes($Stdin); $process.StandardInput.BaseStream.Write($bytes, 0, $bytes.Length); $process.StandardInput.Close()
    $errors = $process.StandardError.ReadToEndAsync()
    $output = $process.StandardOutput.ReadToEnd()
    $process.WaitForExit()
    return [pscustomobject]@{ Code = $process.ExitCode; Out = $output.Trim(); Err = $errors.Result.Trim() }
}

function Invoke-Git([string]$Folder, [string[]]$Arguments, [switch]$Loose) {
    $result = Invoke-Native $Git (@('-C', $Folder, '-c', 'core.autocrlf=false') + $Arguments)
    if ($result.Code -ne 0 -and -not $Loose) {
        $text = ($result.Out + "`n" + $result.Err).Trim()
        Stop-Refused ("git $($Arguments[0]) failed: " + $text.Substring([Math]::Max(0, $text.Length - 600)))
    }
    return $result.Out
}

function Get-Token {
    # The credential helper reads its query from a file here: a pipe from .NET reaches git empty.
    $query = Join-Path ([IO.Path]::GetTempPath()) ('tigr-credential-' + [Guid]::NewGuid().ToString('N') + '.txt')
    [IO.File]::WriteAllText($query, "protocol=https`nhost=github.com`n`n", (New-Object Text.ASCIIEncoding))
    try {
        $reply = [pscustomobject]@{ Out = ((cmd /c "`"$Git`" credential fill < `"$query`"") -join "`n") }
    } finally { Remove-Item $query -Force -ErrorAction SilentlyContinue }
    foreach ($line in $reply.Out -split "`n") { if ($line.StartsWith('password=')) { return $line.Substring(9).Trim() } }
    Stop-Refused 'no GitHub credential is stored for github.com'
}
function Invoke-Api([string]$Method, [string]$Path, $Body = $null, [string]$File = '', [string]$ContentType = 'application/json', [string]$ApiHost = 'api.github.com', [switch]$Anonymous) {
    $headers = @{ Accept = 'application/vnd.github+json'; 'User-Agent' = 'tigr-module' }
    if (-not $Anonymous) { $headers.Authorization = 'Bearer ' + (Get-Token) }
    $arguments = @{ Method = $Method; Uri = "https://$ApiHost$Path"; Headers = $headers; UseBasicParsing = $true }
    if ($File) { $arguments.InFile = $File; $arguments.ContentType = $ContentType }
    elseif ($null -ne $Body) { $arguments.Body = [Text.Encoding]::UTF8.GetBytes(($Body | ConvertTo-Json -Depth 6 -Compress)); $arguments.ContentType = $ContentType }
    try {
        $response = Invoke-WebRequest @arguments
        $text = $response.Content
        if ($text -is [byte[]]) { $text = [Text.Encoding]::UTF8.GetString($text) }
        return [pscustomobject]@{ Status = [int]$response.StatusCode; Body = $(if ($text) { $text | ConvertFrom-Json } else { $null }) }
    } catch [Net.WebException] {
        $failure = $_.Exception.Response
        if (-not $failure) { throw }
        $reader = New-Object IO.StreamReader($failure.GetResponseStream())
        $text = $reader.ReadToEnd()
        $parsed = $null; try { $parsed = $text | ConvertFrom-Json } catch { $parsed = [pscustomobject]@{ message = $text } }
        return [pscustomobject]@{ Status = [int]$failure.StatusCode; Body = $parsed }
    }
}

function Test-Name([string]$Name) {
    # Only tigr_<words>. (tigr-anything and tigr-daomai are projects, not modules, and never go through this tool.)
    if ($Name -cnotmatch '^tigr_[a-z0-9]+(_[a-z0-9]+)*$') { Stop-Refused "'$Name' is not a module name: use tigr_<lowercase words joined by underscores>" }
}

function Test-NewName([string]$Name) {
    if ($Name -cnotmatch '^tigr_[a-z0-9]+(_[a-z0-9]+)*$') { Stop-Refused "'$Name' is not a name for a new module: use tigr_<lowercase words joined by underscores>" }
}

function Get-ClaimFile([string]$Name) { Join-Path $Claims ($Name + '.json') }

function Assert-Claim([string]$Name, [string]$Who) {
    $path = Get-ClaimFile $Name
    if (-not (Test-Path $path)) { Stop-Refused "$Name is not claimed: run 'claim $Name' first" }
    $held = Get-Content $path -Raw | ConvertFrom-Json
    if ($held.owner -ne $Who) { Stop-Refused "$Name is claimed by $($held.owner), not by $Who" }
}

function Write-Text([string]$Path, [string]$Text) { [IO.File]::WriteAllText($Path, ($Text -replace "`r`n", "`n"), $Utf8) }

# JSON in the layout of the existing update.json files: two spaces, no escaping beyond what JSON requires.
function ConvertTo-Text($Value, [int]$Depth = 0) {
    $pad = '  ' * ($Depth + 1); $end = '  ' * $Depth
    if ($null -eq $Value) { return 'null' }
    if ($Value -is [bool]) { return $Value.ToString().ToLower() }
    if ($Value -is [int] -or $Value -is [long] -or $Value -is [double]) { return [string]$Value }
    if ($Value -is [string]) {
        $builder = New-Object Text.StringBuilder '"'
        foreach ($c in $Value.ToCharArray()) {
            switch ($c) { '"' { [void]$builder.Append('\"') } '\' { [void]$builder.Append('\\') } "`n" { [void]$builder.Append('\n') } "`r" { [void]$builder.Append('\r') } "`t" { [void]$builder.Append('\t') }
                default { if ([int]$c -lt 32) { [void]$builder.Append(('\u{0:x4}' -f [int]$c)) } else { [void]$builder.Append($c) } } }
        }
        return $builder.Append('"').ToString()
    }
    if ($Value -is [System.Collections.IDictionary]) { $pairs = @($Value.Keys | ForEach-Object { @{ k = $_; v = $Value[$_] } }) }
    elseif ($Value -is [pscustomobject]) { $pairs = @($Value.PSObject.Properties | ForEach-Object { @{ k = $_.Name; v = $_.Value } }) }
    else {
        $items = @($Value)
        if ($items.Count -eq 0) { return '[]' }
        return "[`n" + (($items | ForEach-Object { $pad + (ConvertTo-Text $_ ($Depth + 1)) }) -join ",`n") + "`n$end]"
    }
    if ($pairs.Count -eq 0) { return '{}' }
    return "{`n" + (($pairs | ForEach-Object { $pad + (ConvertTo-Text ([string]$_.k) 0) + ': ' + (ConvertTo-Text $_.v ($Depth + 1)) }) -join ",`n") + "`n$end}"
}

function Read-Update([string]$Folder) { Get-Content (Join-Path $Folder 'update.json') -Raw -Encoding UTF8 | ConvertFrom-Json }

function Invoke-Search([string]$Word) {
    $found = 0
    foreach ($folder in Get-ChildItem $Workspace -Directory | Where-Object { $_.Name -match '^tigr[-_]' } | Sort-Object Name) {
        $text = ''
        $update = Join-Path $folder.FullName 'update.json'
        if (Test-Path $update) { try { $data = Read-Update $folder.FullName; $text = "$($data.description) $(@($data.imports) -join ' ')" } catch {} }
        if (("$($folder.Name) $text").ToLower().Contains($Word.ToLower())) { $found++; $shown = $text.Trim(); "{0}: {1}" -f $folder.Name, $shown.Substring(0, [Math]::Min(150, $shown.Length)) }
    }
    if (Test-Path $Claims) {
        foreach ($claim in Get-ChildItem $Claims -Filter '*.json') {
            $held = Get-Content $claim.FullName -Raw | ConvertFrom-Json
            if (("$($claim.BaseName) $($held.purpose)").ToLower().Contains($Word.ToLower())) { $found++; "$($claim.BaseName): claimed by $($held.owner): $($held.purpose)" }
        }
    }
    if ($found -eq 0) { "nothing mentions '$Word': check the Rust and Go libraries before writing from scratch" }
}

function Invoke-Claim($Options) {
    $name = $Options.Positional[0]; Test-NewName $name
    $local = Join-Path $Workspace $name
    if (Test-Path $local) { Stop-Refused "$local already exists: extend that module, or split it if it is already large" }
    if ((Invoke-Api GET "/repos/$Owner/$name").Status -eq 200) { Stop-Refused "github.com/$Owner/$name already exists: clone it and extend it" }
    New-Item -ItemType Directory -Force $Claims | Out-Null
    $path = Get-ClaimFile $name
    $record = (@{ owner = $Options.Single.owner; purpose = $Options.Single.purpose; time = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') } | ConvertTo-Json -Compress)
    try {
        $stream = [IO.File]::Open($path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
        $bytes = $Utf8.GetBytes($record); $stream.Write($bytes, 0, $bytes.Length); $stream.Close()
    } catch [IO.IOException] {
        $held = Get-Content $path -Raw | ConvertFrom-Json
        if ($held.owner -ne $Options.Single.owner) { Stop-Refused "$name is already claimed by $($held.owner) for: $($held.purpose)" }
    }
    "claimed $name"
}

function New-Scaffold([string]$Folder, [string]$Name, [string]$Description, $Imports, [string]$Upstream, [string]$UpstreamLicense, [bool]$Private, [bool]$Push = $true) {
    $main = $Imports[0]
    $sub = Join-Path $Folder $main
    New-Item -ItemType Directory -Force $sub | Out-Null
    $templateSub = Join-Path $Template 'base64'
    foreach ($license in 'LICENSE-MIT', 'LICENSE-APACHE') { Copy-Item (Join-Path $templateSub $license) (Join-Path $sub $license) }
    $origin = ''
    if ($Upstream) {
        $origin = "`n## Origin`n`n$Upstream`n"
        if ($UpstreamLicense) {
            Copy-Item $UpstreamLicense (Join-Path $sub 'LICENSE-UPSTREAM')
            $origin += "`nThe upstream license text is in ``LICENSE-UPSTREAM``. Keep it and its copyright notice in every release.`n"
        }
    }
    Write-Text "$Folder\README.md" "# $Name`n`n$Description`n`n## Install`n`n``````sh`ndaomai install $Name`n```````n`n## Import`n`n``````python`nimport $main`n```````n$origin"
    Write-Text "$sub\MODULE_MAP.md" "# Module map`n`n## Capabilities`n`nDistribution ``$Name`` exposes ``import $main``.`n`n| Capability | Public API | Verified targets |`n| --- | --- | --- |`n`n## Source ownership`n`n## Dependencies`n`n- No import edges found.`n"
    Write-Text "$sub\__init__.tg" "# ${main}: public re-exports for $Name`n"
    New-Item -ItemType Directory -Force "$Folder\tests" | Out-Null
    Write-Text "$Folder\tests\.gitkeep" ''
    Write-Text "$Folder\.gitignore" "work/`nplanning/`n__tgcache__/`n*.exe`n*.zip`n"
    Write-Text "$Folder\update.json" ((ConvertTo-Text ([ordered]@{ name = $Name; description = $Description; summary = ''; domain = ''; use_when = ''; keywords = @(); latest = ''; versions = [ordered]@{}; imports = @($Imports); verified_targets = @() })) + "`n")
    if (-not (Test-Path "$Folder\.git")) { Invoke-Git $Folder @('init', '-q', '-b', 'main') | Out-Null }
    Invoke-Git $Folder @('remote', 'add', 'origin', "https://github.com/$Owner/$Name.git") -Loose | Out-Null
    Invoke-Git $Folder @('add', '-A') | Out-Null
    Invoke-Git $Folder @('-c', 'user.name=tigr', '-c', 'user.email=tigr@localhost', 'commit', '-q', '-m', 'chore: scaffold the module') | Out-Null
    if ($Push) { Invoke-Git $Folder @('push', '-q', '-u', 'origin', 'main') | Out-Null }
}

function Invoke-Create($Options) {
    $name = $Options.Positional[0]; Test-NewName $name
    $who = $Options.Single.owner; Assert-Claim $name $who
    $description = $Options.Single.description; $imports = @($Options.Many.import)
    if (-not $description -or $imports.Count -eq 0) { Stop-Refused 'create needs --description and --import' }
    $folder = Join-Path $Workspace $name
    if (Test-Path $folder) { Stop-Refused "$folder already exists" }
    if (-not (Test-Path $Template)) { Stop-Refused "template module missing: $Template" }
    $private = $Options.Flags.Contains('private')
    # Local first: the module is created and worked on here; the GitHub repository is made when GitHub allows
    # (creating many in a short time is refused), by `create` itself or later by `publish-pending`.
    $remote = $false
    if (-not $Options.Flags.Contains('local')) {
        $made = Invoke-Api POST '/user/repos' @{ name = $name; private = $private; description = $description }
        if ($made.Status -eq 201) { $remote = $true }
        elseif ($made.Status -eq 422) { Stop-Refused "github.com/$Owner/$name already exists: clone it and extend it" }
        else { "GitHub did not create the repository now (status $($made.Status)); continuing locally, run publish-pending later" }
    }
    New-Scaffold $folder $name $description $imports $Options.Single.upstream $Options.Single['upstream-license'] $private $remote
    if ($remote) { "created $folder and https://github.com/$Owner/$name ($(if ($private) { 'private' } else { 'public' }))" }
    else { "created $folder locally; its GitHub repository will be made by publish-pending" }
    'write the sources under the <import>/ subfolder (never at the repository root), tests under tests/,'
    'then edit update.json (imports), MODULE_MAP.md and README.md, commit with git -C, and run `release` when the repository exists.'
}

function Invoke-PublishPending($Options) {
    $delay = if ($Options.Single.delay) { [int]$Options.Single.delay } else { 120 }
    $limit = if ($Options.Single.limit) { [int]$Options.Single.limit } else { 100 }
    $made = 0; $blocked = $false
    # Discover by claim file, not by a tigr-/tigr_ name pattern: a standalone project (e.g. TigrResourceInspector,
    # DaoMaiVM-style names) is claimed the same way a module is but never matches that pattern, so a name filter
    # here would silently skip it forever.
    $candidates = if (Test-Path $Claims) {
        Get-ChildItem $Claims -Filter '*.json' | ForEach-Object {
            $n = $_.BaseName; $f = Join-Path $Workspace $n
            if (Test-Path $f) { Get-Item $f }
        }
    } else { @() }
    foreach ($folder in $candidates | Sort-Object Name) {
        $name = $folder.Name; $d = $folder.FullName
        if (-not (Test-Path "$d\.git") -or -not (Test-Path "$d\update.json")) { continue }
        if ((Invoke-Native $Git @('-C', $d, 'rev-parse', '--verify', 'HEAD')).Code -ne 0) { continue }
        if ((Invoke-Api GET "/repos/$Owner/$name").Status -eq 200) { continue }
        if ($made -ge $limit) { "limit reached: stopping"; break }
        $update = Read-Update $d
        if ($made -gt 0) { "waiting $delay s before the next repository"; Start-Sleep $delay }
        $r = Invoke-Api POST '/user/repos' @{ name = $name; private = $false; description = [string]$update.description }
        if ($r.Status -ne 201 -and $r.Status -ne 422) { "${name}: GitHub refused (status $($r.Status)); stop here and run publish-pending again later"; $blocked = $true; break }
        Invoke-Git $d @('remote', 'remove', 'origin') -Loose | Out-Null
        Invoke-Git $d @('remote', 'add', 'origin', "https://github.com/$Owner/$name.git") | Out-Null
        $pushed = Invoke-Native $Git @('-C', $d, 'push', '-q', '-u', 'origin', 'main')
        if ($pushed.Code -ne 0) { "${name}: repository exists but the push failed: $($pushed.Err)"; continue }
        $made++; "${name}: repository created and main pushed"
    }
    "done: $made repositories created$(if ($blocked) { '; GitHub is still limiting creation, try again later' })"
    if ($blocked) { exit 2 }
}
# adopt OLD NEW: rename an unused empty repository on GitHub into a new module and scaffold it.
function Invoke-Adopt($Options) {
    $old = $Options.Positional[0]; $name = $Options.Positional[1]; Test-Name $old; Test-NewName $name
    $description = $Options.Single.description; $imports = @($Options.Many.import)
    if (-not $description -or $imports.Count -eq 0) { Stop-Refused 'adopt needs --description and --import' }
    $oldFolder = Join-Path $Workspace $old; $folder = Join-Path $Workspace $name
    if (Test-Path $folder) { Stop-Refused "$folder already exists" }
    if ((Invoke-Api GET "/repos/$Owner/$name").Status -eq 200) { Stop-Refused "github.com/$Owner/$name already exists" }
    $remote = Invoke-Api GET "/repos/$Owner/$old"
    if ($remote.Status -ne 200) { Stop-Refused "github.com/$Owner/$old does not exist" }
    $refs = Invoke-Native $Git @('ls-remote', "https://github.com/$Owner/$old.git")
    $scaffoldOnly = $false
    if ($refs.Out) {
        # A repository that holds only the coordinator's scaffold commit counts as unused.
        if (-not (Test-Path "$oldFolder\.git")) { Stop-Refused "$old has content on GitHub and no local clone to check: only empty or scaffold-only repositories can be adopted" }
        $subjects = @((Invoke-Git $oldFolder @('log', '--format=%s', 'origin/main')) -split "`n" | Where-Object { $_ })
        $dirty = Invoke-Git $oldFolder @('status', '--porcelain')
        $unpushed = Invoke-Git $oldFolder @('rev-list', '--count', 'origin/main..HEAD')
        if ($subjects.Count -ne 1 -or $subjects[0] -ne 'chore: scaffold the module' -or $dirty -or $unpushed -ne '0') { Stop-Refused "$old has real content: only empty or scaffold-only repositories can be adopted" }
        $scaffoldOnly = $true
    }
    if (Test-Path $oldFolder) {
        $names = @(Get-ChildItem $oldFolder -Force | Where-Object { $_.Name -ne '.git' })
        $commits = Invoke-Native $Git @('-C', $oldFolder, 'rev-parse', '--verify', 'HEAD')
        if (-not $scaffoldOnly -and ($names.Count -gt 0 -or $commits.Code -eq 0)) { Stop-Refused "$oldFolder holds files or commits: not removing it" }
        if ($scaffoldOnly) { Get-ChildItem $oldFolder -Force | Where-Object { $_.Name -ne '.git' } | Remove-Item -Recurse -Force; Move-Item $oldFolder $folder }
        else { Remove-Item $oldFolder -Recurse -Force }
    }
    New-Item -ItemType Directory -Force $Claims | Out-Null
    $claim = Get-ClaimFile $name
    if (Test-Path $claim) { Assert-Claim $name $Options.Single.owner } else { Write-Text $claim ((@{ owner = $Options.Single.owner; purpose = $description; time = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') } | ConvertTo-Json -Compress)) }
    $renamed = Invoke-Api PATCH "/repos/$Owner/$old" @{ name = $name; description = $description; private = $false }
    if ($renamed.Status -ne 200) { Stop-Refused "GitHub refused the rename ($($renamed.Status)): $($renamed.Body.message)" }
    Start-Sleep 5
    New-Scaffold $folder $name $description $imports '' '' $false
    "adopted $old as ${name} - https://github.com/$Owner/$name (public, scaffold pushed)"
}
function Test-Install([string]$Name, [string]$Version, $Imports) {
    $environment = @{}
    $repository = Invoke-Api GET "/repos/$Owner/$Name"
    if ($repository.Status -eq 200 -and $repository.Body.private) { $environment.DAOMAI_GITHUB_AUTH = 'Authorization: Bearer ' + (Get-Token) }
    $project = Join-Path ([IO.Path]::GetTempPath()) ('tigr-install-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory $project | Out-Null
    try {
        $result = Invoke-Native $Daomai @('install', "$Name-$Version") $project -Environment $environment
        $modules = Join-Path $project 'modules'
        $found = @(); if (Test-Path $modules) { $found = @(Get-ChildItem $modules -Recurse -Filter '*.tg' | ForEach-Object { $_.FullName.Substring($project.Length + 1) }) }
        if ($result.Code -ne 0 -or $found.Count -eq 0) { Stop-Refused ("released, but 'daomai install $Name-$Version' failed in a clean project:`n" + ($result.Out + $result.Err)) }
        $missing = @($Imports | Where-Object { $item = $_; -not ($found | Where-Object { [IO.Path]::GetFileNameWithoutExtension($_) -eq $item -or $_.Replace('\', '/').Contains("/$item/") }) })
        if ($missing.Count -gt 0) { Stop-Refused "installed, but the import entry for $($missing -join ', ') is not in the ZIP: $($found -join ', ')" }
        "released $Name v$Version and installed it in a clean project ($($found.Count) .tg files)"
    } finally { Remove-Item $project -Recurse -Force -ErrorAction SilentlyContinue }
}

function Invoke-Release($Options) {
    $name = $Options.Positional[0]; Test-Name $name
    if (Test-Path (Get-ClaimFile $name)) { Assert-Claim $name $Options.Single.owner }
    $version = $Options.Single.version
    if ($version -notmatch '^\d+\.\d+\.\d+$') { Stop-Refused '--version must look like 1.2.3' }
    $folder = Join-Path $Workspace $name
    if (-not (Test-Path "$folder\.git")) { Stop-Refused "$folder is not a repository" }
    $tag = "v$version"
    if ((Invoke-Api GET "/repos/$Owner/$name").Status -ne 200) { Stop-Refused "github.com/$Owner/$name does not exist yet: run publish-pending (it creates repositories slowly, GitHub limits fast creation), then release" }
    if (Invoke-Git $folder @('tag', '--list', $tag)) { Stop-Refused "$tag already exists: choose a new version" }
    if (Invoke-Git $folder @('status', '--porcelain')) { Stop-Refused 'commit your changes first: the working tree is not clean' }
    $update = Read-Update $folder
    if (-not $update.imports -or -not $update.description) { Stop-Refused 'update.json needs description and imports' }
    foreach ($required in 'README.md') { if (-not (Test-Path "$folder\$required")) { Stop-Refused "$required is missing" } }
    # MODULE_MAP.md may be at root (legacy) or inside the import subfolder (new standard layout)
    if (-not (Test-Path "$folder\MODULE_MAP.md") -and -not (Get-ChildItem $folder -Recurse -Filter 'MODULE_MAP.md' -ErrorAction SilentlyContinue | Where-Object { $_.FullName -ne "$folder\MODULE_MAP.md" })) { Stop-Refused 'MODULE_MAP.md is missing (expected at root or inside the import subfolder)' }
    $tracked = @((Invoke-Git $folder @('ls-files')) -split "`n" | Where-Object { $_ })
    $files = @($tracked | Where-Object { $_ -notmatch '^(tests/|planning/|work/)|^(update\.json|\.gitignore|\.gitattributes)$' })
    if (-not ($files | Where-Object { $_ -like 'LICENSE*' -or $_ -like '*/LICENSE*' })) { Stop-Refused 'a license file is missing' }
    if (-not ($files | Where-Object { $_ -match '^[^/]+\.tg$|^[^/]+/__init__\.tg$' })) { Stop-Refused 'no .tg source file at the root or in a package folder' }
    if (-not ($tracked | Where-Object { $_ -like 'tests/*' -and $_ -notlike '*.gitkeep' })) { Stop-Refused 'tests/ has no test files' }
    foreach ($file in $tracked) {
        if ($file -match '(?i)\.(jks|pass|key|pem|pfx|keystore|p12)$|(^|/)\.env') { Stop-Refused "$file looks like a secret: remove it from the repository history first" }
        $text = [Text.Encoding]::GetEncoding(28591).GetString([IO.File]::ReadAllBytes("$folder\$file"))
        if ($text -match 'BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]{20}|github_pat_[A-Za-z0-9_]{20}') { Stop-Refused "$file looks like a secret: remove it from the repository history first" }
    }
    $verified = $Options.Single.verified
    if (-not $verified) { Stop-Refused '--verified must list the targets you actually ran the tests on' }
    $dependencies = [ordered]@{}
    foreach ($item in @($Options.Many.dependency)) {
        $pair = $item -split '=', 2
        if (-not (Test-Path (Join-Path $Workspace "$($pair[0])\update.json"))) { Stop-Refused "dependency $($pair[0]) is not a module in $Workspace" }
        $dependencies[$pair[0]] = $pair[1]
    }

    $scratch = Join-Path ([IO.Path]::GetTempPath()) ('tigr-release-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory $scratch | Out-Null
    try {
        $archive = Join-Path $scratch "$name-$tag.zip"
        # The same packer the GitHub workflow runs: identical bytes on every machine.
        $packed = Invoke-Native 'powershell.exe' @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Pack, '-Repo', $folder, '-Rev', 'HEAD', '-Out', $archive, '-Git', $Git)
        if ($packed.Code -ne 0) { Stop-Refused ($packed.Err + "`n" + $packed.Out) }
        $digest = (($packed.Out -split "`n" | Where-Object { $_ -like 'sha256=*' } | Select-Object -First 1)).Substring(7).Trim()
        $versions = [ordered]@{}
        if ($update.versions) { foreach ($property in $update.versions.PSObject.Properties) { $versions[$property.Name] = $property.Value } }
        $versions[$tag] = [ordered]@{ url = "https://github.com/$Owner/$name/releases/download/$tag/$name-$tag.zip"; sha256 = $digest; date = (Get-Date -Format 'yyyy-MM-dd'); dependencies = $dependencies }
        $next = [ordered]@{ name = $name;description = $update.description; summary = [string]$update.summary; domain = [string]$update.domain; use_when = [string]$update.use_when; keywords = @($update.keywords | Where-Object { $_ }); latest = $tag; versions = $versions; imports = @($update.imports); verified_targets = @($verified -split ',') }
        Write-Text "$folder\update.json" ((ConvertTo-Text $next) + "`n")
        Invoke-Git $folder @('add', 'update.json') | Out-Null
        Invoke-Git $folder @('-c', 'user.name=tigr', '-c', 'user.email=tigr@localhost', 'commit', '-q', '-m', "release: $name $tag") | Out-Null
        Invoke-Git $folder @('tag', $tag) | Out-Null
        Invoke-Git $folder @('push', '-q', 'origin', 'main') | Out-Null
        Invoke-Git $folder @('push', '-q', 'origin', $tag) | Out-Null
        if ($tracked -contains '.github/workflows/release.yml') {
            # GitHub Actions publishes from the tag; wait for the release, then compare the asset.
            "tag $tag pushed: waiting for the release workflow (https://github.com/$Owner/$name/actions)"
            $deadline = (Get-Date).AddMinutes(20); $published = $null
            while ((Get-Date) -lt $deadline -and -not $published) {
                Start-Sleep 15
                $found = Invoke-Api GET "/repos/$Owner/$name/releases/tags/$tag"
                if ($found.Status -eq 200 -and @($found.Body.assets | Where-Object { $_.name -eq "$name-$tag.zip" }).Count -gt 0) { $published = $found.Body }
            }
            if (-not $published) { Stop-Refused "no release appeared within 20 minutes: open https://github.com/$Owner/$name/actions to see why the workflow stopped" }
            $assetDigest = ($published.assets | Where-Object { $_.name -eq "$name-$tag.zip" }).digest
            if ($assetDigest -and $assetDigest -ne "sha256:$digest") { Stop-Refused "the published ZIP has digest $assetDigest, expected sha256:$digest" }
            Test-Install $name $version @($update.imports)
            return
        }
        $release = Invoke-Api POST "/repos/$Owner/$name/releases" @{ tag_name = $tag; name = "$name $tag"; body = [string]$update.description }
        if ($release.Status -ne 201) { Stop-Refused "GitHub refused the release ($($release.Status)): $($release.Body.message)" }
        $asset = Invoke-Api POST "/repos/$Owner/$name/releases/$($release.Body.id)/assets?name=$name-$tag.zip" -File $archive -ContentType 'application/zip' -ApiHost 'uploads.github.com'
        if ($asset.Status -ne 201) { Stop-Refused "GitHub refused the ZIP ($($asset.Status)): $($asset.Body.message)" }
        if ($asset.Body.digest -and $asset.Body.digest -ne "sha256:$digest") { Stop-Refused "GitHub's digest differs from the ZIP built here" }
    } finally { Remove-Item $scratch -Recurse -Force -ErrorAction SilentlyContinue }
    Test-Install $name $version @($update.imports)
}

function Invoke-Info($Options) {
    $name = $Options.Positional[0]; Test-Name $name
    $folder = Join-Path $Workspace $name
    "local: $(if (Test-Path $folder) { 'yes' } else { 'no' })"
    if (Test-Path (Get-ClaimFile $name)) { 'claim: ' + (Get-Content (Get-ClaimFile $name) -Raw) }
    if (Test-Path "$folder\update.json") { $data = Read-Update $folder; "latest: $(if ($data.latest) { $data.latest } else { '(not released)' }) imports: $(@($data.imports) -join ', ')" }
    "github: $(if ((Invoke-Api GET "/repos/$Owner/$name").Status -eq 200) { 'public' } else { 'not found or private' })"
}

# --name value options; repeatable ones are collected in Many, bare switches in Flags.
$Repeatable = 'import', 'dependency'
$Switches = 'private', 'local'
$Options = @{ Positional = @(); Single = @{}; Many = @{ import = @(); dependency = @() }; Flags = New-Object Collections.Generic.HashSet[string] }
$arguments = @($args)
for ($i = 1; $i -lt $arguments.Count; $i++) {
    $token = [string]$arguments[$i]
    if ($token.StartsWith('--')) {
        $key = $token.Substring(2)
        if ($Switches -contains $key) { [void]$Options.Flags.Add($key) }
        elseif ($i + 1 -ge $arguments.Count) { Write-Error "refused: --$key needs a value"; exit 1 }
        elseif ($Repeatable -contains $key) { $Options.Many[$key] += [string]$arguments[++$i] }
        else { $Options.Single[$key] = [string]$arguments[++$i] }
    } else { $Options.Positional += $token }
}
try {
    switch ($arguments[0]) {
        'search' { Invoke-Search $Options.Positional[0] }
        'claim' { Invoke-Claim $Options }
        'create' { Invoke-Create $Options }
        'release' { Invoke-Release $Options }
        'info' { Invoke-Info $Options }
        'adopt' { Invoke-Adopt $Options }
        'publish-pending' { Invoke-PublishPending $Options }
        default { Get-Content $PSCommandPath -TotalCount 14 | ForEach-Object { $_ -replace '^# ?', '' }; exit 1 }
    }
} catch [InvalidOperationException] {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}

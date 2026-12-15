# Bring tigr_* (and old tigr-*) repositories to the safe part of the module standard, in bulk.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File standardize_modules.ps1 [-Apply] [-Skip name,...] [-Only name,...]
#
# Without -Apply it only prints what it would do. For each repository it:
#   1. skips it when the working tree is dirty or it has no commits;
#   2. returns a detached HEAD to main when HEAD is already contained in main;
#   3. adds the standard .gitignore lines and stops tracking planning/, work/, caches and build output
#      (the files stay on disk) in one commit;
#   4. fast-forwards main from origin when only behind, and pushes the unpushed commits of the owner when only ahead
#      (never forced; a diverged repository is reported and left alone; a secret scan runs before every push).
# It never edits sources, update.json, releases or tags.

param([switch]$Apply, [string[]]$Skip = @('tigr-anything'), [string[]]$Only = @())

# powershell -File passes -Skip a,b,c as one string
$Skip = @($Skip | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$Only = @($Only | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$ErrorActionPreference = 'Continue'
$Workspace = if ($env:TIGR_WORKSPACE) { $env:TIGR_WORKSPACE } else { 'E:\github' }
$Git = if ($env:GIT) { $env:GIT } elseif (Test-Path 'e:\github\Tigr\work\git\cmd\git.exe') { 'e:\github\Tigr\work\git\cmd\git.exe' } else { 'git' }
$ignoreLines = 'work/', 'planning/', '__tgcache__/', '*.exe', '*.zip'
$forbidden = '^(work|planning|__tgcache__|__pycache__)/|\.(exe|zip|pyc)$'
$secretFile = '\.(jks|pass|key|pem|pfx|keystore|p12)$|(^|/)\.env'
$secretText = 'BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]{20}|github_pat_[A-Za-z0-9_]{20}'
$Utf8 = New-Object Text.UTF8Encoding $false

function G($Folder, [string[]]$Arguments) { $o = & $Git -C $Folder -c core.autocrlf=false @Arguments 2>$null; $script:code = $LASTEXITCODE; if ($o -is [array]) { $o -join "`n" } else { [string]$o } }

foreach ($folder in Get-ChildItem $Workspace -Directory | Where-Object { $_.Name -match '^tigr[-_]' -and $Skip -notcontains $_.Name -and ($Only.Count -eq 0 -or $Only -contains $_.Name) } | Sort-Object Name) {
    $n = $folder.Name; $d = $folder.FullName; $notes = New-Object Collections.Generic.List[string]
    if (-not (Test-Path "$d\.git")) { "{0,-22} skipped: not a git repository" -f $n; continue }
    [void](G $d @('rev-parse', '--verify', 'HEAD'))
    if ($script:code -ne 0) { "{0,-22} skipped: no commits" -f $n; continue }
    if (G $d @('status', '--porcelain')) { "{0,-22} skipped: uncommitted changes" -f $n; continue }
    [void](G $d @('fetch', '-q', 'origin'))
    [void](G $d @('rev-parse', '--verify', 'origin/main'))
    if ($script:code -ne 0) { "{0,-22} skipped: no origin/main" -f $n; continue }

    $branch = G $d @('rev-parse', '--abbrev-ref', 'HEAD')
    if ($branch -ne 'main') {
        [void](G $d @('rev-parse', '--verify', 'main'))
        $hasMain = ($script:code -eq 0)
        if ($branch -eq 'HEAD' -and $hasMain) {
            [void](G $d @('merge-base', '--is-ancestor', 'HEAD', 'main'))
            if ($script:code -eq 0) { $notes.Add('detached HEAD -> main'); if ($Apply) { [void](G $d @('checkout', '-q', 'main')) } }
            else { "{0,-22} skipped: detached HEAD holds commits that are not on main" -f $n; continue }
        } else { "{0,-22} skipped: on branch '$branch'" -f $n; continue }
    }

    # .gitignore and untracked working files
    $ignorePath = Join-Path $d '.gitignore'
    $present = @(); if (Test-Path $ignorePath) { $present = @((Get-Content $ignorePath) | ForEach-Object { $_.Trim() }) }
    $missing = @($ignoreLines | Where-Object { $present -notcontains $_ -and $present -notcontains ('/' + $_) })
    $tracked = @((G $d @('ls-files')) -split "`n" | Where-Object { $_ })
    $drop = @($tracked | Where-Object { $_ -match $forbidden })
    if ($missing.Count -gt 0) { $notes.Add(".gitignore +" + ($missing -join ' ')) }
    if ($drop.Count -gt 0) { $notes.Add("stop tracking $($drop.Count) files ($(((($drop | ForEach-Object { ($_ -split '/')[0] }) | Sort-Object -Unique) -join ', ')))") }
    if ($Apply -and ($missing.Count -gt 0 -or $drop.Count -gt 0)) {
        if ($missing.Count -gt 0) {
            $text = ''; if (Test-Path $ignorePath) { $text = [IO.File]::ReadAllText($ignorePath); if ($text.Length -gt 0 -and -not $text.EndsWith("`n")) { $text += "`n" } }
            [IO.File]::WriteAllText($ignorePath, $text + (($missing -join "`n") + "`n"), $Utf8)
            [void](G $d @('add', '.gitignore'))
        }
        foreach ($top in @($drop | ForEach-Object { ($_ -split '/')[0] } | Sort-Object -Unique)) { if ($top -notmatch '\.') { [void](G $d @('rm', '-r', '-q', '--cached', '--', $top)) } }
        foreach ($file in @($drop | Where-Object { ($_ -split '/')[0] -match '\.' -or $_ -notmatch '/' })) { [void](G $d @('rm', '-q', '--cached', '--ignore-unmatch', '--', $file)) }
        [void](G $d @('-c', 'user.name=tigr', '-c', 'user.email=tigr@localhost', 'commit', '-q', '-m', 'chore: ignore working files and stop tracking planning and build output'))
    }

    # Sync with origin
    $ahead = [int](G $d @('rev-list', '--count', 'origin/main..main')); $behind = [int](G $d @('rev-list', '--count', 'main..origin/main'))
    if ($Apply) { $ahead = [int](G $d @('rev-list', '--count', 'origin/main..HEAD')); $behind = [int](G $d @('rev-list', '--count', 'HEAD..origin/main')) }
    $wouldAhead = $ahead + $(if (-not $Apply -and ($missing.Count -gt 0 -or $drop.Count -gt 0)) { 1 } else { 0 })
    if ($ahead -gt 0 -and $behind -gt 0) { $notes.Add("DIVERGED ($ahead ahead, $behind behind): left alone"); "{0,-22} {1}" -f $n, ($notes -join '; '); continue }
    if ($behind -gt 0) { $notes.Add("fast-forward $behind commits from origin"); if ($Apply) { [void](G $d @('merge', '--ff-only', '-q', 'origin/main')) } }
    if ($wouldAhead -gt 0) {
        # Secret scan of everything that would leave this machine
        $danger = @()
        $range = 'origin/main..HEAD'
        if ($Apply -or $ahead -gt 0) {
            $danger += @((G $d @('diff', '--name-only', $range)) -split "`n" | Where-Object { $_ -match $secretFile })
            # Files that must not become public: plans and build output first added by the unpushed commits
            $leak = @((G $d @('log', '--diff-filter=A', '--name-only', '--format=', $range)) -split "`n" | Where-Object { $_ -match $forbidden } | Select-Object -Unique)
            if ($leak.Count -gt 0) { $danger += "unpushed commits would publish $($leak.Count) working files (" + (($leak | Select-Object -First 2) -join ', ') + ")" }
            $added = G $d @('diff', '-U0', $range)
            if ($added -match $secretText) { $danger += 'secret-like text in the diff' }
        }
        if ($danger.Count -gt 0) { $notes.Add("NOT PUSHED, secret-like content: " + ($danger -join ', ')) }
        else {
            $notes.Add("push $wouldAhead commits")
            if ($Apply) { [void](G $d @('push', '-q', 'origin', 'main')); if ($script:code -ne 0) { $notes.Add('PUSH FAILED') } }
        }
    }
    "{0,-22} {1}" -f $n, $(if ($notes.Count) { $notes -join '; ' } else { 'already standard' })
}

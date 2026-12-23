# Build the library ZIP that `daomai install tigr-anything` uses, from committed files only.
# The repository also holds the CLI, the MCP server and plugin files, which daomai cannot install, so the
# ZIP is packed from a temporary tree with just the library files.
#
#   pwsh packaging/pack_core.ps1 -Packer <Tigr/module/ci/pack-module.ps1> -Out file.zip [-Tag vX.Y.Z]
#
# With -Tag, update.json must describe exactly this ZIP. The SHA-256 is printed as `sha256=<hex>`.
param([Parameter(Mandatory)][string]$Packer, [Parameter(Mandatory)][string]$Out, [string]$Tag = '', [string]$Git = 'git')

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$index = Join-Path ([IO.Path]::GetTempPath()) ([IO.Path]::GetRandomFileName())
$saved = $env:GIT_INDEX_FILE
try {
    $env:GIT_INDEX_FILE = $index
    & $Git -C $repo read-tree HEAD
    $keep = 'anything', 'tests', 'README.md', 'MODULE_MAP.md', 'LICENSE-APACHE', 'LICENSE-MIT', 'update.json'
    $drop = @(& $Git -C $repo ls-tree --name-only HEAD | Where-Object { $keep -notcontains $_ })
    & $Git -C $repo rm -r -q -f --cached -- $drop
    if ($LASTEXITCODE -ne 0) { throw 'cannot drop the files that are not part of the library' }
    $tree = & $Git -C $repo write-tree
    if ($LASTEXITCODE -ne 0) { throw 'cannot write the package tree' }
} finally {
    $env:GIT_INDEX_FILE = $saved
    Remove-Item -LiteralPath $index -ErrorAction SilentlyContinue
}
$commit = 'package tree' | & $Git -C $repo -c user.name=pack -c user.email=pack@localhost commit-tree $tree
if ($LASTEXITCODE -ne 0) { throw 'cannot create the package commit' }
$arguments = @{ Repo = $repo; Rev = $commit; Out = $Out; Git = $Git }
if ($Tag) { $arguments.Tag = $Tag }
& $Packer @arguments
exit $LASTEXITCODE

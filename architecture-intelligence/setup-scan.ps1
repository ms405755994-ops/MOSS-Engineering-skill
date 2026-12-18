[CmdletBinding()]
param([Parameter(Mandatory)][string]$ToolRoot)

$ErrorActionPreference = 'Stop'
$lock = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot '../docs/P2_TOOLCHAIN_LOCK.yaml')
$entry = [regex]::Match($lock, '(?ms)^  gitleaks:\r?\n(?<body>.*?)(?=^  \w+:\r?$|\z)').Groups['body'].Value
$version = [regex]::Match($entry, "(?m)^    target: '(\d+\.\d+\.\d+)'\r?$").Groups[1].Value
$archiveHash = [regex]::Match($entry, "(?m)^    official_archive_sha256: '([a-f0-9]{64})'\r?$").Groups[1].Value
$binaryHash = [regex]::Match($entry, "(?m)^    binary_sha256: '([a-f0-9]{64})'\r?$").Groups[1].Value
if (!$version -or !$archiveHash -or !$binaryHash) { throw 'Canonical Gitleaks Windows pin is incomplete.' }

$target = Join-Path $ToolRoot "gitleaks/$version"
$binary = Join-Path $target 'gitleaks.exe'
if (Test-Path -LiteralPath $binary -PathType Leaf) {
    if ((Get-FileHash -LiteralPath $binary).Hash -ne $binaryHash) { throw 'Unexpected cached Gitleaks digest.' }
    return
}

$scratch = Join-Path ([IO.Path]::GetTempPath()) ("moss-gitleaks-" + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $scratch
$archive = Join-Path $scratch 'gitleaks.zip'
$temporaryBinary = Join-Path $scratch 'gitleaks.exe'
try {
    $url = "https://github.com/gitleaks/gitleaks/releases/download/v$version/gitleaks_" + $version + "_windows_x64.zip"
    Invoke-WebRequest -Uri $url -OutFile $archive -TimeoutSec 45
    if ((Get-FileHash -LiteralPath $archive).Hash -ne $archiveHash) { throw 'Unexpected Gitleaks archive digest.' }
    $zip = [IO.Compression.ZipFile]::OpenRead($archive)
    try {
        $member = $zip.GetEntry('gitleaks.exe')
        if (!$member) { throw 'Pinned archive is missing its expected binary.' }
        [IO.Compression.ZipFileExtensions]::ExtractToFile($member, $temporaryBinary)
    } finally { $zip.Dispose() }
    if ((Get-FileHash -LiteralPath $temporaryBinary).Hash -ne $binaryHash) { throw 'Unexpected Gitleaks binary digest.' }
    $null = New-Item -ItemType Directory -Path $target -Force
    [IO.File]::Move($temporaryBinary, $binary)
} finally {
    Remove-Item -LiteralPath $archive, $temporaryBinary -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $scratch -ErrorAction SilentlyContinue
}

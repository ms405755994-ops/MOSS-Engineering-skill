# Shared Windows Semgrep runtime checks for version probes and report-only scans.
function Get-SemgrepRegularItem([string]$Path, [bool]$Directory) {
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    if ($item.PSIsContainer -ne $Directory -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw [IO.InvalidDataException]::new('Semgrep runtime contains a linked or unexpected path.')
    }
    $item
}

function Get-SemgrepFileDigest([string]$Path) {
    $stream = [IO.File]::OpenRead($Path)
    try { [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream)).ToLowerInvariant() }
    finally { $stream.Dispose() }
}

function Get-SemgrepRuntime([string]$Launcher) {
    $launcherItem = Get-SemgrepRegularItem $Launcher $false
    $scripts = $launcherItem.Directory
    $venv = $scripts.Parent
    if ($scripts.Name -ne 'Scripts' -or !$venv -or $launcherItem.Name -ne 'semgrep.exe') {
        throw [IO.InvalidDataException]::new('Expected a Windows venv Scripts/semgrep.exe.')
    }
    for ($dir = $scripts; $dir; $dir = $dir.Parent) {
        $null = Get-SemgrepRegularItem $dir.FullName $true
    }

    $configPath = Join-Path $venv.FullName 'pyvenv.cfg'
    $pythonPath = Join-Path $scripts.FullName 'python.exe'
    $corePath = Join-Path $venv.FullName 'Lib/site-packages/semgrep/bin/semgrep-core.exe'
    $pathFields = @{}
    $null = Get-SemgrepRegularItem $configPath $false
    foreach ($line in [IO.File]::ReadLines($configPath)) {
        if ($line -match '^\s*(home|include-system-site-packages|version)\s*=\s*(.+?)\s*$') {
            if ($pathFields.ContainsKey($Matches[1])) {
                throw [IO.InvalidDataException]::new('Duplicate Semgrep venv configuration field.')
            }
            $pathFields[$Matches[1]] = $Matches[2]
        }
    }
    if ($pathFields['include-system-site-packages'] -ne 'false' -or
        $pathFields.version -notmatch '^(\d+)\.(\d+)\.\d+$' -or !$pathFields.home -or
        ![IO.Path]::IsPathFullyQualified($pathFields.home)) {
        throw [IO.InvalidDataException]::new('Semgrep requires an isolated Python venv with an absolute base interpreter.')
    }
    $dllName = "python$($Matches[1])$($Matches[2]).dll"
    $baseHome = [IO.Path]::GetFullPath($pathFields.home)
    $base = Get-SemgrepRegularItem $baseHome $true
    for ($dir = $base; $dir; $dir = $dir.Parent) {
        $null = Get-SemgrepRegularItem $dir.FullName $true
    }
    $basePython = Join-Path $baseHome 'python.exe'
    $baseDll = Join-Path $baseHome $dllName

    $null = Get-SemgrepRegularItem $basePython $false
    $null = Get-SemgrepRegularItem $baseDll $false
    $null = Get-SemgrepRegularItem (Join-Path $baseHome 'Lib') $true
    $null = Get-SemgrepRegularItem (Join-Path $baseHome 'DLLs') $true
    $records = [Collections.Generic.List[string]]::new()
    $records.Add('moss-semgrep-runtime-v2')
    $null = Get-SemgrepRegularItem $pythonPath $false
    $null = Get-SemgrepRegularItem $corePath $false
    foreach ($file in @($launcherItem.FullName, (Join-Path $scripts.FullName 'pysemgrep.exe'))) {
        $entry = Get-SemgrepRegularItem $file $false
        if ($entry.Length -gt 1MB) {
            throw [IO.InvalidDataException]::new('Unrecognized Semgrep console launcher size.')
        }
        $embedded = [regex]::Matches(
            [Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($entry.FullName)),
            '#!(?:"(?<path>[^"\r\n]+)"|(?<path>[^"\r\n]+))\r?\n(?:\r?\n)?PK\x03\x04')
        if ($embedded.Count -ne 1 -or $embedded[0].Groups['path'].Value -ne $pythonPath) {
            throw [IO.InvalidDataException]::new('Semgrep console launcher targets a different interpreter.')
        }
    }

    foreach ($root in @($venv, $base)) {
        $isBase = $root.FullName -eq $base.FullName
        $label = if ($isBase) { 'base' } else { 'venv' }
        $pending = [Collections.Generic.Stack[IO.DirectoryInfo]]::new()
        $pending.Push($root)
        while ($pending.Count) {
            $directory = $pending.Pop()
            foreach ($entry in $directory.EnumerateFileSystemInfos()) {
                if ($entry -is [IO.DirectoryInfo] -and $isBase) {
                    if ($directory.FullName -eq $base.FullName -and $entry.Name -notin @('Lib','DLLs')) { continue }
                    if ($entry.Name -eq '__pycache__' -or
                        ($directory.FullName -eq (Join-Path $baseHome 'Lib') -and $entry.Name -eq 'site-packages')) { continue }
                }
                if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                    throw [IO.InvalidDataException]::new('Semgrep runtime contains a linked path.')
                }
                if ($entry -is [IO.DirectoryInfo]) { $pending.Push($entry); continue }
                $relative = [IO.Path]::GetRelativePath($root.FullName, $entry.FullName).Replace('\', '/')
                if ($relative -notmatch '/' -and $isBase -and
                    ($entry.Name -like '*._pth' -or $entry.Name -eq 'pyvenv.cfg')) {
                    throw [IO.InvalidDataException]::new('Semgrep base Python contains a path override.')
                }
                if ($relative -notmatch '/' -and !$isBase -and
                    ($entry.Name -in @('pip-install-report.json','moss-local-settings.yml') -or $entry.Name -like 'semgrep-*.whl')) {
                    continue
                }
                $records.Add("${label}:$relative $(Get-SemgrepFileDigest $entry.FullName)")
            }
        }
    }
    $ordered = $records.ToArray()
    [Array]::Sort($ordered, [StringComparer]::Ordinal)
    $digest = [Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes(($ordered -join [char]10)))
    [pscustomobject]@{
        SHA256 = [Convert]::ToHexString($digest).ToLowerInvariant()
        Entries = $records.Count - 1
        InterpreterPath = $pythonPath
        BasePythonPath = $basePython
    }
}

function Set-SemgrepProcessEnvironment([Diagnostics.ProcessStartInfo]$Process, [string]$Settings) {
    foreach ($key in @($Process.Environment.Keys)) {
        if ($key -match '^(PYTHON|SEMGREP_)') { $null = $Process.Environment.Remove($key) }
    }
    $Process.Environment['PATH'] = (Split-Path -Parent $Process.FileName) + ';' + [Environment]::SystemDirectory
    $Process.Environment['PYTHONDONTWRITEBYTECODE'] = '1'
    $Process.Environment['PYTHONNOUSERSITE'] = '1'
    $Process.Environment['PYTHONSAFEPATH'] = '1'
    $Process.Environment['PYTHONPYCACHEPREFIX'] = "$Settings.pycache"
    $Process.Environment['SEMGREP_SEND_METRICS'] = 'off'
    $Process.Environment['SEMGREP_ENABLE_VERSION_CHECK'] = '0'
    $Process.Environment['SEMGREP_APP_URL'] = 'http://127.0.0.1:1'
    $Process.Environment['SEMGREP_SETTINGS_FILE'] = $Settings
    foreach ($key in @('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY')) { $Process.Environment[$key] = 'http://127.0.0.1:1' }
    $Process.Environment['NO_PROXY'] = ''
}

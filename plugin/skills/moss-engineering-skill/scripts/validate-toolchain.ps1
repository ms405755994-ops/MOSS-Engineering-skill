[CmdletBinding()]
param(
    [ValidateSet('OpenSpec', 'Superpowers', 'Gitleaks', 'Semgrep')]
    [string[]]$Tools = @('OpenSpec', 'Superpowers', 'Gitleaks', 'Semgrep'),
    [string]$ToolRoot = (Join-Path $env:LOCALAPPDATA 'MOSS-Engineering-tools'),
    [string]$CodexHome = $env:CODEX_HOME,
    [string]$LockPath,
    [ValidatePattern('^[a-fA-F0-9]{64}$')][string]$SemgrepRuntimeSHA256,
    [switch]$UsePath,
    [switch]$AsJson
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'semgrep-integrity.ps1')
if (!$LockPath) {
    $bundled = Join-Path $PSScriptRoot 'P2_TOOLCHAIN_LOCK.yaml'
    $LockPath = if (Test-Path -LiteralPath $bundled -PathType Leaf) { $bundled }
        else { Join-Path $PSScriptRoot '../docs/P2_TOOLCHAIN_LOCK.yaml' }
}
$lockText = Get-Content -LiteralPath $LockPath -Raw -Encoding UTF8
$locked = @{}
foreach ($section in [regex]::Matches($lockText, '(?ms)^  (openspec|superpowers|gitleaks|semgrep):\r?\n(.*?)(?=^  \w+:|\z)')) {
    $key = $section.Groups[1].Value
    if ($locked.ContainsKey($key)) { throw "Duplicate tool in MOSS version lock: $key" }
    $fields = @{}
    foreach ($match in [regex]::Matches($section.Groups[2].Value,
            '(?m)^    (target|source|binary_sha256|manifest_sha256|official_win_x64_wheel_sha256|runtime_sha256):[ \t]*([^\r\n]+)')) {
        $field = $match.Groups[1].Value
        if ($fields.ContainsKey($field)) { throw "Duplicate lock field: $key/$field" }
        $fields[$field] = $match.Groups[2].Value.Trim().Trim("'")
    }
    $hashField = switch ($key) {
        'superpowers' { 'manifest_sha256' }
        'semgrep' { 'official_win_x64_wheel_sha256' }
        default { 'binary_sha256' }
    }
    if ($fields.target -notmatch '^\d+\.\d+\.\d+$' -or $fields.source -notmatch '^https://' -or
        $fields[$hashField] -cnotmatch '^[0-9a-f]{64}$') { throw "Invalid tool lock: $key" }
    if ($fields.runtime_sha256 -and $fields.runtime_sha256 -cnotmatch '^[0-9a-f]{64}$') {
        throw 'Invalid Semgrep runtime SHA-256 in tool lock.'
    }
    $locked[$key] = $fields
}
if ($locked.Count -ne 4) { throw 'The MOSS version lock must declare four targets.' }

function Get-Digest([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Invoke-VersionProbe([string]$Path, [string]$Argument, [bool]$IsSemgrep) {
    $setup = [Diagnostics.ProcessStartInfo]::new($Path)
    $setup.UseShellExecute = $false
    $setup.RedirectStandardOutput = $true
    $setup.RedirectStandardError = $true
    $setup.ArgumentList.Add($Argument)
    $setup.Environment['DO_NOT_TRACK'] = '1'
    $settings = $null
    if ($IsSemgrep) {
        $settings = [IO.Path]::GetTempFileName()
        $setup.WorkingDirectory = Split-Path -Parent $Path
        Set-SemgrepProcessEnvironment $setup $settings
    }
    $process = $null
    try {
        $process = [Diagnostics.Process]::Start($setup)
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        if (!$process.WaitForExit(30000)) {
            $process.Kill($true)
            return @{ ExitCode = $null; Version = $null; Reason = 'Version probe timed out.' }
        }
        $null = $stderr.GetAwaiter().GetResult()
        $value = $stdout.GetAwaiter().GetResult()
        $match = [regex]::Match($value, '(?m)^(?:OpenSpec[ \t]+)?v?(\d+\.\d+\.\d+)(?:[ \t]+\([^\r\n]+\))?[ \t]*\r?$')
        return @{ ExitCode = $process.ExitCode; Version = $match.Groups[1].Value; Reason = $null }
    } finally {
        if ($process) { $process.Dispose() }
        if ($settings) { [IO.File]::Delete($settings) }
    }
}

$result = @(
    foreach ($tool in $Tools) {
        $pin = $locked[$tool]
        $expected = $pin.target
        $item = [ordered]@{ Tool = $tool; ExpectedVersion = $expected; ObservedVersion = $null
            Status = 'BLOCKED'; Path = $null; SHA256 = $null; Command = $null; ExitCode = $null; Detail = $null
            Source = $pin.source; SourceStatus = 'BLOCKED'; SourceEvidence = $null; Discovery = $null }
        if ($tool -eq 'Superpowers') {
            $cache = if ($CodexHome) { Join-Path $CodexHome 'plugins/cache' }
            $installed = if ($cache -and (Test-Path -LiteralPath $cache -PathType Container)) {
                foreach ($marketplace in Get-ChildItem -LiteralPath $cache -Directory) {
                    $base = Join-Path $marketplace.FullName 'superpowers'
                    if (!(Test-Path -LiteralPath $base -PathType Container)) { continue }
                    foreach ($directory in Get-ChildItem -LiteralPath $base -Directory) {
                        $manifest = Join-Path $directory.FullName '.codex-plugin/plugin.json'
                        if (Test-Path -LiteralPath $manifest -PathType Leaf) {
                            [pscustomobject]@{ Path = $manifest; Marketplace = $marketplace.Name; Version = $directory.Name }
                        }
                    }
                }
            }
            $selected = @($installed | Where-Object { $_.Version -eq $expected })
            if ($selected.Count -eq 1) {
                $item.Path = $selected[0].Path
                $item.Discovery = $selected[0].Marketplace
                try {
                    $metadata = Get-Content -LiteralPath $item.Path -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable
                    $item.SHA256 = Get-Digest $item.Path
                    $item.ObservedVersion = $metadata.version
                    $item.SourceEvidence = $item.Path
                    $item.SourceStatus = if ($item.SHA256 -eq $pin.manifest_sha256) { 'PASS' } else { 'FAIL' }
                    if ($metadata.name -eq 'superpowers' -and $metadata.version -eq $expected -and
                        $item.SourceStatus -eq 'PASS') {
                        $item.Status = 'UNVERIFIED'
                        $item.Detail = 'Locked cache manifest matched; current invocation requires host evidence.'
                    } else {
                        $item.Status = 'FAIL'
                        $item.Detail = 'Cached manifest identity, version or digest differs from the lock.'
                    }
                } catch {
                    $item.Status = 'FAIL'
                    $item.SourceStatus = 'UNVERIFIED'
                    $item.Detail = 'Cached manifest could not be verified.'
                }
            } elseif ($installed) {
                $item.Status = 'FAIL'
                $item.SourceStatus = 'UNVERIFIED'
                $item.ObservedVersion = ($installed.Version | Sort-Object -Unique) -join ', '
                $item.Detail = if ($selected.Count) { 'Multiple caches contain the locked version.' }
                    else { 'The locked version is absent.' }
            } else {
                $item.Detail = 'No Superpowers cache manifest was found in the selected Codex home.'
            }
            [pscustomobject]$item
            continue
        }

        $candidate = switch ($tool) {
            'OpenSpec' { Join-Path $ToolRoot 'openspec/openspec.exe' }
            'Gitleaks' { Join-Path $ToolRoot "gitleaks/$expected/gitleaks.exe" }
            'Semgrep' { Join-Path $ToolRoot "semgrep/$expected/Scripts/semgrep.exe" }
        }
        $item.Discovery = 'ToolRoot'
        if (!(Test-Path -LiteralPath $candidate -PathType Leaf) -and $UsePath) {
            $found = Get-Command "$($tool.ToLowerInvariant()).exe" -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($found) { $candidate = $found.Source; $item.Discovery = 'PATH' }
        }
        if ($tool -eq 'Semgrep') {
            $item.InstallStatus = 'BLOCKED'
            $item.ExecutionStatus = 'BLOCKED'
            $item.RuntimeSHA256 = $null
            $item.ExpectedRuntimeSHA256 = if ($SemgrepRuntimeSHA256) { $SemgrepRuntimeSHA256 } else { $pin.runtime_sha256 }
            $item.RuntimeEntries = $null
            $item.InterpreterPath = $null
            $item.BasePythonPath = $null
            $venv = Split-Path -Parent (Split-Path -Parent $candidate)
            if (Test-Path -LiteralPath $venv -PathType Container) {
                $item.SourceStatus = 'UNVERIFIED'
                try {
                    $parent = Get-SemgrepRegularItem $venv $true
                    for ($dir = $parent.Parent; $dir; $dir = $dir.Parent) {
                        $null = Get-SemgrepRegularItem $dir.FullName $true
                    }
                    $wheels = @(Get-ChildItem -LiteralPath $venv -File -Filter "semgrep-$expected-*-win_amd64.whl")
                    if ($wheels.Count -eq 1) {
                        $wheel = Get-SemgrepRegularItem $wheels[0].FullName $false
                        $item.SourceEvidence = $wheel.FullName
                        $item.SourceStatus = if ((Get-Digest $wheel.FullName) -eq $pin.official_win_x64_wheel_sha256) {
                            'PASS'
                        } else { 'FAIL' }
                    } elseif ($wheels.Count) {
                        $item.SourceStatus = 'FAIL'
                    }
                } catch { $item.SourceStatus = 'FAIL' }
            }
            if ($item.SourceStatus -eq 'FAIL') {
                $item.Status = 'FAIL'
                $item.Detail = 'Official Semgrep wheel evidence differs from the lock or cannot be trusted. Semgrep was not started.'
                [pscustomobject]$item
                continue
            }
        }
        if (!(Test-Path -LiteralPath $candidate -PathType Leaf)) {
            $item.Detail = 'Executable unavailable in the selected tool scope.'
            [pscustomobject]$item
            continue
        }
        $item.Path = (Get-Item -LiteralPath $candidate).FullName
        $argument = if ($tool -eq 'Semgrep') { '--version' } else { 'version' }
        try {
            $item.SHA256 = Get-Digest $item.Path
            if ($tool -ne 'Semgrep') {
                $item.SourceEvidence = $item.Path
                $item.SourceStatus = if ($item.SHA256 -eq $pin.binary_sha256) { 'PASS' } else { 'FAIL' }
            } else {
                $item.InstallStatus = 'UNVERIFIED'
                if ($item.SourceStatus -ne 'PASS') {
                    $item.Detail = 'Official Windows wheel evidence is missing. Semgrep was not started.'
                    [pscustomobject]$item
                    continue
                }
                $runtime = Get-SemgrepRuntime $item.Path
                $item.RuntimeSHA256 = $runtime.SHA256
                $item.RuntimeEntries = $runtime.Entries
                $item.InterpreterPath = $runtime.InterpreterPath
                $item.BasePythonPath = $runtime.BasePythonPath
                if (!$item.ExpectedRuntimeSHA256) {
                    $item.Detail = 'Trusted installation SHA-256 is missing. Semgrep was not started.'
                    [pscustomobject]$item
                    continue
                }
                if ($runtime.SHA256 -ne $item.ExpectedRuntimeSHA256) {
                    $item.InstallStatus = 'FAIL'
                    $item.Status = 'FAIL'
                    $item.Detail = 'Installed Semgrep runtime differs from its approved SHA-256. Semgrep was not started.'
                    [pscustomobject]$item
                    continue
                }
                $item.InstallStatus = 'PASS'
            }
            if ($item.SourceStatus -eq 'FAIL') {
                $item.Status = 'FAIL'
                $item.Command = $null
                $item.Detail = 'Artifact differs from the lock or source is ambiguous. Executable was not started.'
                [pscustomobject]$item
                continue
            }
            $item.Command = @($item.Path, $argument)
            $probe = Invoke-VersionProbe $item.Path $argument ($tool -eq 'Semgrep')
            $item.ExitCode = $probe.ExitCode
            $item.ObservedVersion = $probe.Version
            if ($probe.ExitCode -eq 0 -and $probe.Version -eq $expected) {
                $item.Status = 'PASS'
                $item.Detail = 'Version command matched the lock. SourceStatus describes artifact provenance.'
            } else {
                $item.Status = 'FAIL'
                $item.Detail = if ($probe.Reason) { $probe.Reason } else { 'Version probe failed or differed from the lock.' }
            }
            if ($tool -eq 'Semgrep') {
                $item.ExecutionStatus = $item.Status
                if ((Get-SemgrepRuntime $item.Path).SHA256 -ne $item.RuntimeSHA256) {
                    $item.InstallStatus = 'FAIL'
                    $item.Status = 'FAIL'
                    $item.Detail = 'Semgrep runtime changed during version validation.'
                }
            }
        } catch {
            $item.Status = 'FAIL'
            if ($tool -eq 'Semgrep') {
                if ($item.Command) {
                    $item.ExecutionStatus = 'FAIL'
                    $item.Detail = 'Semgrep version or runtime could not be reverified.'
                } else {
                    $item.InstallStatus = 'FAIL'
                    $item.Detail = 'Semgrep runtime layout, interpreter binding or file integrity could not be verified. Semgrep was not started.'
                }
            } else {
                $item.Detail = 'The executable could not be checked.'
            }
        }
        [pscustomobject]$item
    }
)
if ($AsJson) { ConvertTo-Json -InputObject $result -Depth 6 } else { $result }

[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$ScanRoot,
    [string]$ProjectRoot = $ScanRoot,
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_.:/-]{0,127}$')][string]$ProjectId,
    [Parameter(Mandatory)][string]$ReportDirectory,
    [ValidateSet('Gitleaks', 'Semgrep')][string[]]$Tools = @('Gitleaks', 'Semgrep'),
    [string]$SemgrepRules,
    [switch]$IncludeGitHistory,
    [string]$ToolRoot = (Join-Path $env:LOCALAPPDATA 'MOSS-Engineering-tools'),
    [ValidatePattern('^[a-fA-F0-9]{64}$')][string]$SemgrepRuntimeSHA256,
    [switch]$UsePath,
    [ValidateRange(1, 3600)][int]$TimeoutSec = 300
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'semgrep-integrity.ps1')
function Get-OrdinaryDirectory([string]$Path) {
    $info = Get-Item -LiteralPath $Path -Force
    if (!$info.PSIsContainer -or $info -isnot [IO.DirectoryInfo]) { throw 'Expected a filesystem directory.' }
    for ($dir = $info; $dir; $dir = $dir.Parent) {
        if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'A directory path crosses a reparse point.' }
    }
    $info
}

function Test-InScope([string]$Path, [string]$Base) {
    $relative = [IO.Path]::GetRelativePath($Base, $Path)
    return (![IO.Path]::IsPathRooted($relative) -and $relative -notmatch '^\.\.(?:[/\\]|$)')
}

function Get-TextSHA256([string]$Text) {
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($Text))).ToLowerInvariant()
}

$project = (Get-OrdinaryDirectory $ProjectRoot).FullName
$root = (Get-OrdinaryDirectory $ScanRoot).FullName
if (!(Test-InScope $root $project)) { throw 'ScanRoot must be inside ProjectRoot.' }
if (!$ProjectId) { $ProjectId = 'path:' + (Get-TextSHA256 $project.ToUpperInvariant()) }
$identity = [ordered]@{
    ProjectId = $ProjectId; ProjectRoot = $project; Scope = [IO.Path]::GetRelativePath($project, $root)
}
$identityDigest = Get-TextSHA256 (ConvertTo-Json -InputObject $identity -Compress)
$output = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ReportDirectory))
if (Test-InScope $output $project) { throw 'Choose a report directory outside the project.' }
if (Test-Path -LiteralPath $output) { throw 'Choose a new report directory for this run.' }
$null = Get-OrdinaryDirectory (Split-Path -Parent $output)
$null = New-Item -ItemType Directory -Path $output
$rules = if ($SemgrepRules -and (Test-Path -LiteralPath $SemgrepRules -PathType Leaf)) {
    Get-Item -LiteralPath $SemgrepRules -Force
}
if ($rules) {
    $null = Get-OrdinaryDirectory $rules.DirectoryName
    if ($rules.Attributes -band [IO.FileAttributes]::ReparsePoint) { $rules = $null }
}

function Get-ScanFingerprint([string]$HistoryHead) {
    $records = [System.Collections.Generic.List[string]]::new()
    $records.Add("identity:$identityDigest")
    if ($HistoryHead) { $records.Add("git-head:$HistoryHead") }
    $pending = [System.Collections.Generic.Stack[string]]::new()
    $pending.Push($root)
    while ($pending.Count) {
        foreach ($entry in Get-ChildItem -LiteralPath $pending.Pop() -Force) {
            if ($entry.Name -eq '.git') { continue }
            if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                throw 'The scan scope contains a reparse point.'
            }
            if ($entry.PSIsContainer) { $pending.Push($entry.FullName); continue }
            $relative = [IO.Path]::GetRelativePath($root, $entry.FullName).Replace('\', '/')
            $hash = (Get-FileHash -LiteralPath $entry.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
            $records.Add("$hash  $relative")
        }
    }
    if ($rules) {
        $rulesHash = (Get-FileHash -LiteralPath $rules.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        $records.Add("rules:$rulesHash")
    }
    $ordered = $records.ToArray()
    [Array]::Sort($ordered, [StringComparer]::Ordinal)
    [pscustomobject]@{
        SHA256 = Get-TextSHA256 ($ordered -join [char]10)
        Entries = $records.Count
    }
}

function Invoke-Scan([string]$Path, [string[]]$Arguments, [string]$Name) {
    $info = [Diagnostics.ProcessStartInfo]::new($Path)
    $info.UseShellExecute = $false
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.StandardOutputEncoding = [Text.Encoding]::UTF8
    $info.StandardErrorEncoding = [Text.Encoding]::UTF8
    $info.WorkingDirectory = $output
    foreach ($arg in $Arguments) { $info.ArgumentList.Add($arg) }
    $info.Environment['DO_NOT_TRACK'] = '1'
    if ($Name -eq 'Semgrep') {
        Set-SemgrepProcessEnvironment $info (Join-Path $output 'semgrep-local-settings.yml')
    } else {
        foreach ($key in @('GITLEAKS_CONFIG', 'GITLEAKS_CONFIG_TOML')) { $null = $info.Environment.Remove($key) }
    }
    $began = [DateTimeOffset]::UtcNow.ToString('o')
    $proc = [Diagnostics.Process]::Start($info)
    try {
        $stdout = $proc.StandardOutput.ReadToEndAsync()
        $stderr = $proc.StandardError.ReadToEndAsync()
        if (!$proc.WaitForExit($TimeoutSec * 1000)) {
            $proc.Kill($true)
            return @{ StartedUtc = $began; ExitCode = $null; Output = ''; StderrSHA256 = $null; TimedOut = $true }
        }
        $raw = $stdout.GetAwaiter().GetResult()
        $err = $stderr.GetAwaiter().GetResult()
        $rawDigest = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($raw))).ToLowerInvariant()
        $errDigest = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($err))).ToLowerInvariant()
        return @{ StartedUtc = $began; ExitCode = $proc.ExitCode; Output = $raw; OutputSHA256 = $rawDigest; StderrSHA256 = $errDigest; TimedOut = $false }
    } finally { $proc.Dispose() }
}

function New-ScanResult([string]$Name, [string]$Scope, [string]$Status, [string]$Detail) {
    $outcome = switch ($Status) { 'BLOCKED' { 'missing' } 'UNVERIFIED' { 'incomplete' } default { 'error' } }
    [ordered]@{ Tool = $Name; Scope = $Scope; Status = $Status; Outcome = $outcome; Detail = $Detail; Version = $null
        Command = $null; StartedUtc = $null; ExitCode = $null; OutputSHA256 = $null
        StderrSHA256 = $null; FindingCount = 0; Findings = @(); ScannedFileCount = $null }
}

function Measure-Scanner($Tool, [string]$Scope, [string[]]$Arguments) {
    $result = New-ScanResult $Tool.Tool $Scope 'FAIL' 'Scanner process or JSON validation failed.'
    $result.Version = $Tool.ObservedVersion
    try {
        if ($Tool.Tool -eq 'Semgrep') {
            $result.Detail = 'Semgrep runtime could not be reverified before launch.'
            if ((Get-SemgrepRuntime $Tool.Path).SHA256 -ne $Tool.RuntimeSHA256) {
                $result.Detail = 'Semgrep runtime changed after toolchain validation. Scan was not started.'
                return [pscustomobject]$result
            }
            $result.Detail = 'Scanner process or JSON validation failed.'
        }
        $result.Command = @($Tool.Path) + $Arguments
        $run = Invoke-Scan $Tool.Path $Arguments $Tool.Tool
        $result.StartedUtc = $run.StartedUtc
        $result.ExitCode = $run.ExitCode
        $result.OutputSHA256 = $run.OutputSHA256
        $result.StderrSHA256 = $run.StderrSHA256
        if ($Tool.Tool -eq 'Semgrep' -and (Get-SemgrepRuntime $Tool.Path).SHA256 -ne $Tool.RuntimeSHA256) {
            $result.Detail = 'Semgrep runtime changed during the scan. Results were discarded.'
            return [pscustomobject]$result
        }
        if ($run.TimedOut) { $result.Detail = 'Scanner timed out.'; return [pscustomobject]$result }
        $parsed = ConvertFrom-Json -InputObject $run.Output -AsHashtable -NoEnumerate
        if ($Tool.Tool -eq 'Gitleaks') {
            if ($parsed -isnot [array] -or ($run.ExitCode -notin @(0, 23))) { return [pscustomobject]$result }
            if (@($parsed | Where-Object { $_.Secret -ne 'REDACTED' -or $_.Match -notmatch 'REDACTED' }).Count) {
                $result.Detail = 'A Gitleaks result failed the full-redaction check.'
                return [pscustomobject]$result
            }
            $result.Findings = @($parsed | ForEach-Object {
                @{ RuleId = $_.RuleID; File = $_.File; Line = $_.StartLine; Commit = $_.Commit }
            })
            $findingExit = 23
        } else {
            if (!$parsed.Contains('results') -or !$parsed.Contains('errors') -or
                @($parsed.errors).Count -gt 0 -or ($run.ExitCode -notin @(0, 1))) { return [pscustomobject]$result }
            $result.ScannedFileCount = @($parsed.paths.scanned).Count
            if ($result.ScannedFileCount -eq 0) {
                $result.Status = 'UNVERIFIED'
                $result.Outcome = 'incomplete'
                $result.Detail = 'No file was scanned by the selected rules.'
                return [pscustomobject]$result
            }
            $result.Findings = @($parsed.results | ForEach-Object {
                @{ RuleId = $_.check_id; File = $_.path; Line = $_.start.line; Severity = $_.extra.severity }
            })
            $findingExit = 1
        }
        $result.FindingCount = $result.Findings.Count
        if ($result.FindingCount -eq 0 -and $run.ExitCode -eq 0) {
            $result.Status = 'PASS'
            $result.Outcome = 'clean'
            $result.Detail = 'Scan completed with no findings in this scope.'
        } elseif ($result.FindingCount -gt 0 -and $run.ExitCode -eq $findingExit) {
            $result.Outcome = 'findings'
            $result.Detail = 'Findings require review.'
        } else {
            $result.Detail = 'Scanner exit and parsed findings disagree.'
        }
    } catch {
        if ($result.Command) { $result.Detail = 'Scanner execution or integrity evidence could not be verified.' }
    }
    return [pscustomobject]$result
}

$results = [System.Collections.Generic.List[object]]::new()
$validation = @{ Tools = $Tools; ToolRoot = $ToolRoot; UsePath = $UsePath }
if ($SemgrepRuntimeSHA256) { $validation.SemgrepRuntimeSHA256 = $SemgrepRuntimeSHA256 }
$toolchain = @(& (Join-Path $PSScriptRoot 'validate-toolchain.ps1') @validation)
function Get-HistoryHead {
    if (!$IncludeGitHistory -or 'Gitleaks' -notin $Tools) { return }
    $git = Get-Command git.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (!$git -or $root -ne $project) { return }
    $gitRoot = (& $git.Source --no-optional-locks -C $root rev-parse --show-toplevel 2>$null) -join ''
    if ($LASTEXITCODE -ne 0 -or [IO.Path]::GetFullPath($gitRoot) -ne $root) { return }
    $commit = (& $git.Source --no-optional-locks -C $root rev-parse --verify --quiet HEAD 2>$null) -join ''
    if ($LASTEXITCODE -eq 0 -and $commit -match '^[0-9a-f]{40}([0-9a-f]{24})?$') { $commit }
}

$started = [DateTimeOffset]::UtcNow.ToString('o')
$head = Get-HistoryHead
$before = Get-ScanFingerprint $head
foreach ($tool in $toolchain) {
    $scope = if ($tool.Tool -eq 'Gitleaks') { 'directory' } else { 'local-rules' }
    if ($tool.Status -ne 'PASS') {
        $unavailable = New-ScanResult $tool.Tool $scope $tool.Status $tool.Detail
        $unavailable.Version = $tool.ObservedVersion
        $results.Add([pscustomobject]$unavailable)
        if ($IncludeGitHistory -and $tool.Tool -eq 'Gitleaks') {
            $results.Add([pscustomobject](New-ScanResult $tool.Tool 'git-history' $tool.Status $tool.Detail))
        }
        continue
    }
    if ($tool.Tool -eq 'Gitleaks') {
        $shared = @('--redact=100','--no-banner','--log-level','error','--exit-code','23','--report-format','json','--report-path','-')
        $results.Add((Measure-Scanner $tool 'directory' (@('dir') + $shared + @($root))))
        if ($IncludeGitHistory) {
            if (!$head) {
                $results.Add([pscustomobject](New-ScanResult 'Gitleaks' 'git-history' 'BLOCKED' 'An initialized Git HEAD at ScanRoot is required.'))
            } else {
                $results.Add((Measure-Scanner $tool 'git-history' (@('git') + $shared + @('--log-opts',$head,$root))))
            }
        }
    } elseif (!$rules) {
        $results.Add([pscustomobject](New-ScanResult 'Semgrep' 'local-rules' 'BLOCKED' 'Provide an approved local rule file.'))
    } else {
        $argsForSemgrep = @('scan','--config',$rules.FullName,'--metrics=off','--disable-version-check',
            '--no-autofix','--strict','--error','--json','--oss-only','--no-git-ignore',$root)
        $results.Add((Measure-Scanner $tool 'local-rules' $argsForSemgrep))
    }
}
try { $after = Get-ScanFingerprint (Get-HistoryHead) } catch { $after = $null }
$overall = if (!$after -or $before.SHA256 -ne $after.SHA256) { 'UNVERIFIED' }
    elseif ($results.Status -contains 'FAIL') { 'FAIL' }
    elseif ($results.Status -contains 'BLOCKED') { 'BLOCKED' }
    elseif ($results.Status -contains 'UNVERIFIED') { 'UNVERIFIED' }
    else { 'PASS' }
$report = [ordered]@{ Schema = 2; Mode = 'REPORT_ONLY'; Status = $overall; ScanRoot = $root; GitHistoryHead = $head
    Identity = $identity; IdentitySHA256 = $identityDigest; StartedUtc = $started; FinishedUtc = [DateTimeOffset]::UtcNow.ToString('o')
    Before = $before; After = $after; Toolchain = $toolchain; Results = @($results.ToArray()) }
$jsonPath = Join-Path $output 'security-scan.json'
$markdownPath = Join-Path $output 'security-scan.md'
ConvertTo-Json -InputObject $report -Depth 12 | Set-Content -LiteralPath $jsonPath -Encoding utf8NoBOM
$lines = @('# Security scan', '', "Overall status is **$overall**.", '', "Scope is $root.", '',
    "Before SHA-256 is $($before.SHA256).", "After SHA-256 is $($after.SHA256).", '',
    '| Tool | Scope | Status | Outcome | Version | Exit | Findings |', '|---|---|---|---|---|---|---|')
$lines += @($results | ForEach-Object { "| $($_.Tool) | $($_.Scope) | $($_.Status) | $($_.Outcome) | $($_.Version) | $($_.ExitCode) | $($_.FindingCount) |" })
$lines | Set-Content -LiteralPath $markdownPath -Encoding utf8NoBOM
[pscustomobject]@{ Status = $overall; Json = $jsonPath; Markdown = $markdownPath }
exit (@{ PASS = 0; FAIL = 1; BLOCKED = 2; UNVERIFIED = 3 }[$overall])

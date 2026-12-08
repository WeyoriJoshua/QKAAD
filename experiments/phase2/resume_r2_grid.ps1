<#
QKAAD 7559033 / Reviewer 2 - controlled and resumable 120-configuration grid.

Usage:
  .\resume_r2_grid.ps1 -Mode Preview -Qubits "2,4,6"
  .\resume_r2_grid.ps1 -Mode Run -Qubits "2,4,6"
  .\resume_r2_grid.ps1 -Mode Run -Qubits "8"
  .\resume_r2_grid.ps1 -Mode Audit

A read-only audit runs before Preview.  In Run mode, malformed/short-cap and
partial output folders are MOVED (never deleted) into a timestamped quarantine,
then the runner executes only missing configurations.  Each training result must
contain a valid 200-budget cap and the required detector/attack files to count.
#>
param(
  [ValidateSet('Preview','Run','Audit')][string]$Mode = 'Preview',
  [string]$Root = 'E:\PHD\CYBERSECURITY\REVISED\QKAAD_R2',
  [string]$Python = 'E:\PHD\CYBERSECURITY\REVISED\.venv_qkaad\Scripts\python.exe',
  [string]$Qubits = '2,4,6',
  [string]$Seeds = '123,321,456,789,2026',
  [string]$Depths = '1,2,3',
  [string]$Ansatze = 'RealAmplitudes,EfficientSU2',
  [ValidateRange(1,200)][int]$AccuracyEvery = 10
)
$ErrorActionPreference = 'Stop'
$runner = Join-Path $Root 'QKAAD_Reviewer2_Reproducibility_Package\analysis_code\reviewer2_new_experiments.py'
$audit = Join-Path $PSScriptRoot 'audit_r2_grid.py'
$output = Join-Path $Root 'reviewer2_results'
$logDir = Join-Path $output 'execution_logs'
$auditReport = Join-Path $output 'audit_reports\grid_audit.csv'

if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Python executable missing: $Python" }
if (-not (Test-Path -LiteralPath $runner -PathType Leaf)) { throw "Experiment runner missing: $runner" }
if (-not (Test-Path -LiteralPath $audit -PathType Leaf)) { throw "Audit script missing: $audit" }
New-Item -ItemType Directory -Path $output -Force | Out-Null

Write-Host "===== QKAAD R2 $Mode =====" -ForegroundColor Cyan
Write-Host "Python: $Python"
Write-Host "Runner: $runner"
Write-Host "Results: $output"
Write-Host "Selected qubits: $Qubits; selected seeds: $Seeds; depths: $Depths; ansatze: $Ansatze"

if ($Mode -eq 'Run') {
    Write-Host 'Preflight data integrity and PCA split checks...' -ForegroundColor Cyan
    & $Python $runner --preflight
    if ($LASTEXITCODE -ne 0) { throw "Preflight failed with exit code $LASTEXITCODE" }
    Write-Host 'Preserving incomplete and short-budget folders in a quarantine directory...' -ForegroundColor Yellow
    & $Python $audit --output $output --min-budget 200 --quarantine
} else {
    & $Python $audit --output $output --min-budget 200
}
if ($LASTEXITCODE -ne 0) { throw "Grid audit failed: $LASTEXITCODE" }

$allowedQ = @($Qubits.Split(',') | ForEach-Object { [int]$_.Trim() })
$allowedSeed = @($Seeds.Split(',') | ForEach-Object { [int]$_.Trim() })
$allowedDepth = @($Depths.Split(',') | ForEach-Object { [int]$_.Trim() })
$allowedAnsatz = @($Ansatze.Split(',') | ForEach-Object { $_.Trim() })
$pending = @(Import-Csv -LiteralPath $auditReport | Where-Object {
    $_.status -ne 'valid' -and
    [int]$_.qubits -in $allowedQ -and
    [int]$_.seed -in $allowedSeed -and
    [int]$_.depth -in $allowedDepth -and
    $_.ansatz -in $allowedAnsatz
})
$doneCount = @(Import-Csv -LiteralPath $auditReport | Where-Object { $_.status -eq 'valid' }).Count
Write-Host "Validated already complete: $doneCount / 120. Pending in selected scope: $($pending.Count)" -ForegroundColor Cyan
if ($Mode -ne 'Run') {
    $pending | Select-Object run_key,status,reason | Format-Table -AutoSize
    Write-Host "Report saved: $auditReport"
    exit 0
}
if ($pending.Count -eq 0) {
    Write-Host 'Nothing to run in selected scope.' -ForegroundColor Green
    exit 0
}
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$runnerSha = (Get-FileHash -LiteralPath $runner -Algorithm SHA256).Hash
$progress = Join-Path $logDir 'grid_execution_attempts.csv'
Write-Host "Frozen experiment runner SHA256: $runnerSha" -ForegroundColor Cyan
foreach ($row in $pending) {
    $id = $row.run_key
    $timestamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
    $log = Join-Path $logDir "${timestamp}_${id}.log"
    Write-Host "RUN $id  |  Log: $log" -ForegroundColor Cyan
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    # One configuration per invocation protects existing completed experiments,
    # isolates failures and produces a persistent individual log.
    # Windows PowerShell 5.1 sometimes surfaces native stderr warnings as
    # nonterminating ErrorRecords.  Do not let harmless Qiskit deprecations
    # abort the launcher; use the native process exit code as authority.
    $savedErrorPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $Python $runner `
            --seeds $row.seed `
            --qubits $row.qubits `
            --depths $row.depth `
            --ansatze $row.ansatz `
            --maxeval 200 `
            --accuracy-every $AccuracyEvery `
            --output $output 2>&1 | Tee-Object -FilePath $log
        $exitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $savedErrorPreference
    }
    $timer.Stop()
    $record = [PSCustomObject]@{
        utc_time=$timestamp;run_key=$id;exit_code=$exitCode
        elapsed_seconds=[math]::Round($timer.Elapsed.TotalSeconds,2)
        runner_sha256=$runnerSha;log_path=$log
    }
    $record | Export-Csv -LiteralPath $progress -NoTypeInformation -Append -Force
    if ($exitCode -ne 0) {
        Write-Host "STOP: $id failed (exit code $exitCode). Inspect $log" -ForegroundColor Red
        Write-Host 'Completed previous runs are preserved. Rerun this launcher after resolving the failure.' -ForegroundColor Yellow
        exit $exitCode
    }
    Write-Host "Completed $id" -ForegroundColor Green
}
Write-Host 'Refreshing full-grid audit...' -ForegroundColor Cyan
& $Python $audit --output $output --min-budget 200
if ($LASTEXITCODE -ne 0) { throw 'Final audit failed' }
Write-Host "All selected configurations attempted. Review $auditReport" -ForegroundColor Green

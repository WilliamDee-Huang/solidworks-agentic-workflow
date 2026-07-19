param(
    [Parameter(Mandatory = $false)]
    [string]$ResultPath = "$env:TEMP\solidworks_interactive_probe.json",
    [switch]$KeepOwnedInstance
)

$ErrorActionPreference = "Stop"
$result = [ordered]@{
    ok = $false
    time_utc = [DateTime]::UtcNow.ToString("o")
    runner_pid = $PID
    runner_session_id = (Get-Process -Id $PID).SessionId
    solidworks_pid = $null
    solidworks_session_id = $null
    attached_existing = $false
    launched_by_probe = $false
    same_interactive_session = $false
    error = $null
}

try {
    $ansysNames = @("RunWB2", "AnsysWBU", "Mechanical", "MAPDL", "ansyscl", "AnsysFW")
    $ansys = Get-Process -ErrorAction SilentlyContinue | Where-Object {
        ($ansysNames -contains $_.ProcessName) -or ($_.ProcessName -match '^ANSYS[0-9]+$')
    }
    if ($ansys) {
        throw "Ansys/Mechanical is running; close it before starting SolidWorks automation."
    }

    $existing = @(Get-Process -Name "SLDWORKS" -ErrorAction SilentlyContinue)
    if ($existing.Count -gt 1) {
        throw "Multiple SLDWORKS processes detected; the probe will not choose one implicitly."
    }

    $sw = $null
    if ($existing.Count -eq 1) {
        $sw = [Runtime.InteropServices.Marshal]::GetActiveObject("SldWorks.Application")
        $result.attached_existing = $true
    }
    else {
        $sw = New-Object -ComObject "SldWorks.Application"
        $sw.Visible = $true
        $result.launched_by_probe = $true
        Start-Sleep -Seconds 2
        $existing = @(Get-Process -Name "SLDWORKS" -ErrorAction Stop)
    }

    if ($existing.Count -ne 1) {
        throw "Expected exactly one SLDWORKS process after COM connection."
    }
    $result.solidworks_pid = $existing[0].Id
    $result.solidworks_session_id = $existing[0].SessionId
    $result.same_interactive_session = ($result.runner_session_id -eq $result.solidworks_session_id)
    if (-not $result.same_interactive_session) {
        throw "SolidWorks and the automation runner are in different Windows sessions."
    }
    $result.ok = $true
}
catch {
    $result.error = $_.Exception.ToString()
}
finally {
    if ($result.launched_by_probe -and -not $KeepOwnedInstance -and $null -ne $sw) {
        try { $sw.ExitApp() } catch { }
    }
    $parent = Split-Path -Parent $ResultPath
    if ($parent) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    $result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $ResultPath -Encoding UTF8
    $result | ConvertTo-Json -Depth 5
}

if (-not $result.ok) { exit 2 }

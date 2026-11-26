$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:ONEDNN_PRIMITIVE_CACHE_CAPACITY = '0'
$DataVF = 'C:\VinUni\lab13\Data-VF'
$Student = '2A202603129'
$CvatHost = 'http://localhost:8090'
if (-not (Test-Path -LiteralPath "$DataVF\sequence_05\lidar")) {
    throw "Data-VF not found: $DataVF"
}
& "$PSScriptRoot\.venv\Scripts\Activate.ps1"
Write-Host "Day14 ready. Student: $Student"
Write-Host "Data: $DataVF"
Write-Host "CVAT: $CvatHost"
Write-Host 'Variables: $DataVF, $Student, $CvatHost. Set $CvatUser before using CVAT commands.'

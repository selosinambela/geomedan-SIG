param([switch]$Refresh, [switch]$Offline, [string]$QgisRoot = '')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
if (-not $QgisRoot) {
    $qgisFolder = Get-ChildItem 'C:/Program Files' -Directory -Filter 'QGIS*' | Sort-Object Name -Descending | Select-Object -First 1
    if (-not $qgisFolder) { throw 'QGIS tidak ditemukan. Instal QGIS LTR dengan Python, lalu jalankan ulang atau berikan -QgisRoot.' }
    $QgisRoot = $qgisFolder.FullName
}
$launcher = Join-Path $QgisRoot 'bin/python-qgis-ltr.bat'
if (-not (Test-Path -LiteralPath $launcher)) { $launcher = Join-Path $QgisRoot 'bin/python-qgis.bat' }
if (-not (Test-Path -LiteralPath $launcher)) { throw "Launcher Python QGIS tidak ditemukan: $QgisRoot" }
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONUTF8 = '1'
Push-Location $projectRoot
try {
    $pipelineArgs = @('-m', 'pipeline.run')
    if ($Refresh) { $pipelineArgs += '--refresh' }
    if ($Offline) { $pipelineArgs += '--offline' }
    & $launcher @pipelineArgs
    if ($LASTEXITCODE -ne 0) { throw 'Pipeline gagal; hasil belum boleh dianggap selesai.' }
    & $launcher -m tools.run_tests
    if ($LASTEXITCODE -ne 0) { throw 'Pengujian rumus gagal.' }
    & $launcher -m tools.verify_data
    if ($LASTEXITCODE -ne 0) { throw 'Pemeriksaan integritas data gagal.' }
    & node 'tools/test_core.js'
    if ($LASTEXITCODE -ne 0) { throw 'Pengujian JavaScript gagal.' }
    & node 'tools/verify_site.mjs'
    if ($LASTEXITCODE -ne 0) { throw 'Pemeriksaan website gagal.' }
    & node 'scripts/build-site.mjs'
    if ($LASTEXITCODE -ne 0) { throw 'Paket website gagal.' }
} finally { Pop-Location }

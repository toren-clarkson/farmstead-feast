$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$testPython = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
$testServerJar = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../corrupted-overworld/.cache/paper.jar')).Path
& $testPython tools/install_test_server.py --require-stopped
if ($LASTEXITCODE -ne 0) { throw 'Could not install the test artifacts.' }
$httpHelper = Start-Process -FilePath $testPython -ArgumentList @('-m','http.server','25594','--bind','127.0.0.1','--directory','.cache/client-assets') -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru
try {
    Set-Location -LiteralPath (Join-Path $PSScriptRoot '.cache/client-validation')
    Write-Host 'Minecraft address: 127.0.0.1:25591. Type stop here to save and shut down.'
    & java -Xms256M -Xmx1500M -jar $testServerJar nogui
} finally {
    if (-not $httpHelper.HasExited) { Stop-Process -Id $httpHelper.Id }
}

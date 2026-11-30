[CmdletBinding()]
param()
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
        throw "Python launcher 'py' is required."
    }
    & py -3 --version
    if ($LASTEXITCODE -ne 0) { throw "Python invocation failed." }
    & py -3 -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "Test suite failed." }
    & py -3 .\recommender_cli.py sources
    if ($LASTEXITCODE -ne 0) { throw "CLI smoke test failed." }
    Write-Output "Package verification passed."
}
finally {
    Pop-Location
}

param([switch]$UpdateOnly)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$appExe = Join-Path $projectRoot "dist\OmniSeller\OmniSeller.exe"
if (-not (Test-Path -LiteralPath $appExe)) {
    $appExe = Join-Path $projectRoot "dist\Lashary FBMarketSuite\Lashary FBMarketSuite.exe"
}
$installerScript = Join-Path $PSScriptRoot "OmniSeller_x64.iss"
if (-not (Test-Path -LiteralPath $installerScript)) {
    $installerScript = Join-Path $PSScriptRoot "Lashary_FBMarketSuite_x64.iss"
}
$compilerCandidates = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
    "$env:ProgramFiles(x86)\Inno Setup 7\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles(x86)\Inno Setup 6\ISCC.exe"
)
$compiler = $compilerCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1

if (-not (Test-Path -LiteralPath $appExe)) {
    throw "Packaged application not found. Build the PyInstaller distribution first: $appExe"
}
if (-not $compiler) {
    throw "Inno Setup compiler (ISCC.exe) was not found."
}

$releaseVersion = $env:OMNISELLER_INSTALLER_VERSION
if ([string]::IsNullOrWhiteSpace($releaseVersion)) { $releaseVersion = "2.0.1" }
$arguments = @("/DAppVersion=$releaseVersion")
$outputBase = "OmniSeller_2.0.1_x64_Setup"
if ($UpdateOnly) {
    $arguments += "/DUpdateOnly"
    $outputBase = "OmniSeller_2.0.1_x64_Update"
}
& $compiler @arguments $installerScript
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compilation failed with exit code $LASTEXITCODE."
}

$output = Join-Path $projectRoot "dist\installer\$outputBase.exe"
if (-not (Test-Path -LiteralPath $output)) {
    throw "Installer compiler completed without producing the expected EXE."
}
Write-Output $output

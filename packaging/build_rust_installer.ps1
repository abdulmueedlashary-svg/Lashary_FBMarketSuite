$ErrorActionPreference = "Stop"
if (Test-Path "$env:USERPROFILE\.cargo\bin") {
    $env:PATH = "$env:USERPROFILE\.cargo\bin;$env:PATH"
}
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    $rustupBin = Get-ChildItem -Path "$env:USERPROFILE\.rustup\toolchains" -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName "bin" } |
        Where-Object { Test-Path (Join-Path $_ "cargo.exe") } |
        Select-Object -First 1
    if ($rustupBin) { $env:PATH = "$rustupBin;$env:PATH" }
}

$projectRoot = Split-Path -Parent $PSScriptRoot
$rustUi = Join-Path $projectRoot "rust_app\ui"
$rustApp = Join-Path $projectRoot "rust_app"

Push-Location $rustUi
try {
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "UI build failed with exit code $LASTEXITCODE." }
}
finally {
    Pop-Location
}

$distMaps = Get-ChildItem -Path (Join-Path $rustUi "dist") -Recurse -Filter "*.map" -ErrorAction SilentlyContinue
if ($distMaps) {
    throw "Production UI bundle must not contain source maps: $($distMaps.FullName -join ', ')"
}

Push-Location $rustApp
try {
    # If the workspace drive has < 8 GB free, isolate debug test artifacts into TEMP so the drive never fills up.
    $driveRoot = (Split-Path -Qualifier $rustApp).TrimEnd(':')
    $driveInfo = Get-PSDrive -Name $driveRoot -ErrorAction SilentlyContinue
    $usedTempTestTarget = $false
    $prevTargetDir = $env:CARGO_TARGET_DIR
    if ($driveInfo -and ($driveInfo.Free / 1GB) -lt 8.0) {
        $debugTarget = Join-Path $rustApp "target\debug"
        if (Test-Path -LiteralPath $debugTarget) {
            Write-Output "[Disk Guard] Freeing $debugTarget..."
            Remove-Item -LiteralPath $debugTarget -Recurse -Force -ErrorAction SilentlyContinue
        }
        $env:CARGO_TARGET_DIR = Join-Path $env:TEMP "marketdesk_cargo_test"
        $usedTempTestTarget = $true
        Write-Output "[Disk Guard] Running cargo test in $($env:CARGO_TARGET_DIR) (workspace drive has $([math]::Round($driveInfo.Free/1GB, 2)) GB free)."
    }

    try {
        cargo test --workspace --no-fail-fast
        if ($LASTEXITCODE -ne 0) { throw "Rust tests failed with exit code $LASTEXITCODE." }
    }
    finally {
        if ($usedTempTestTarget) {
            if ($prevTargetDir) { $env:CARGO_TARGET_DIR = $prevTargetDir } else { Remove-Item Env:CARGO_TARGET_DIR -ErrorAction SilentlyContinue }
        }
    }

    cargo build --release -p omniseller-desktop --features custom-protocol
    if ($LASTEXITCODE -ne 0) { throw "Rust desktop release build failed with exit code $LASTEXITCODE." }
    cargo build --release -p omniseller-mcp
    if ($LASTEXITCODE -ne 0) { throw "Rust MCP server release build failed with exit code $LASTEXITCODE." }
}
finally {
    Pop-Location
}

# Automated Binary Secret-Leak Gate: ensure compiled release binaries contain zero raw secrets,
# local developer paths, DPAPI tags, legacy OmniSeller assets, or plaintext stealth/DOM signatures.
$forbiddenPatterns = @(
    "AIzaSyD5",
    "lashary-fbmarketsuite",
    "LasharyFBMS",
    "G:\Saas Softwares",
    "g:\Saas Softwares",
    "marketplace/create/item",
    "webdriver",
    "omniseller-icon.webp",
    "omniseller-studio-plate.webp",
    "OpenJarvis",
    "jarvis serve",
    "AcousticWaveCanvas",
    "marketplace_sharding",
    "ARIA_CORE_PERSONA"
)
$releaseBinaries = @(
    (Join-Path $rustApp "target\release\omniseller-desktop.exe"),
    (Join-Path $rustApp "target\release\marketdesk-mcp.exe")
)
foreach ($binPath in $releaseBinaries) {
    if (-not (Test-Path -LiteralPath $binPath)) {
        throw "Expected release binary missing: $binPath"
    }
    $rawBytes = [System.IO.File]::ReadAllBytes($binPath)
    $rawAscii = [System.Text.Encoding]::ASCII.GetString($rawBytes)
    $rawUtf16 = [System.Text.Encoding]::Unicode.GetString($rawBytes)
    $leaks = @()
    foreach ($pat in $forbiddenPatterns) {
        if ($rawAscii.Contains($pat) -or $rawUtf16.Contains($pat)) {
            $leaks += $pat
        }
    }
    if ($leaks.Count -gt 0) {
        throw "Binary Secret-Leak Gate FAILED for $(Split-Path -Leaf $binPath)! Found forbidden literals: $($leaks -join ', ')"
    }
    Write-Output "[Secret-Leak Gate] PASS: $(Split-Path -Leaf $binPath) (0/$($forbiddenPatterns.Count) forbidden patterns in ASCII+UTF16)"
}

$cargoToml = Join-Path $rustApp "Cargo.toml"
$cargoRaw = Get-Content -LiteralPath $cargoToml -Raw
$versionMatch = [regex]::Match($cargoRaw, '(?m)^version\s*=\s*"([^"]+)"')
$appVersion = if ($versionMatch.Success) { $versionMatch.Groups[1].Value } else { "2.2.0" }

$compilerCandidates = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
)
$compiler = $compilerCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $compiler) {
    throw "Inno Setup compiler (ISCC.exe) not found."
}

$iss = Join-Path $PSScriptRoot "OmniSeller_Rust_x64.iss"
& $compiler "/DAppVersion=$appVersion" $iss
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compilation failed with exit code $LASTEXITCODE."
}

$setupExe = Join-Path $projectRoot "dist\installer\MarketDesk_${appVersion}_x64_Setup.exe"
if (-not (Test-Path -LiteralPath $setupExe)) {
    throw "Expected installer was not produced: $setupExe"
}
Write-Output $setupExe

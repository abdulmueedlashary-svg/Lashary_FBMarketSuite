$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$flutter = (Get-Command flutter -ErrorAction Stop).Source
$backendSpec = Join-Path $projectRoot "Lashary_FlutterBackend.spec"
$flutterProject = Join-Path $projectRoot "flutter_frontend"
$flutterRelease = Join-Path $flutterProject "build\windows\x64\runner\Release"
$flutterExe = Join-Path $flutterRelease "lashary_fbmarketsuite_frontend.exe"
$backendExe = Join-Path $projectRoot "dist\Lashary.Backend.exe"
# Bump this every time the sidecar surface changes; the Inno Setup script
# mirrors the value so the Windows Add/Remove Programs entry stays honest.
$packageVersion = "2.0.1"
$appDirectory = Join-Path $projectRoot "dist\OmniSeller"

Push-Location $projectRoot
try {
    if (-not (Test-Path -LiteralPath $flutter)) {
        throw "Flutter SDK was not found at $flutter"
    }
    Push-Location $flutterProject
    try {
        & $flutter build windows --release
        if ($LASTEXITCODE -ne 0) {
            throw "Flutter application build failed with exit code $LASTEXITCODE."
        }
    }
    finally {
        Pop-Location
    }
    python -m PyInstaller --noconfirm --clean $backendSpec
    if ($LASTEXITCODE -ne 0) {
        throw "Bundled Python backend build failed with exit code $LASTEXITCODE."
    }
    if (-not (Test-Path -LiteralPath $flutterExe)) {
        throw "Flutter release executable was not produced: $flutterExe"
    }
    if (-not (Test-Path -LiteralPath $backendExe)) {
        throw "Bundled Python backend was not produced: $backendExe"
    }

    if (Test-Path -LiteralPath $appDirectory) {
        $outputItem = Get-Item -LiteralPath $appDirectory -Force
        $distItem = Get-Item -LiteralPath (Join-Path $projectRoot "dist") -Force
        $expectedPath = Join-Path $distItem.FullName "OmniSeller"
        if ($outputItem.FullName -ne $expectedPath -or
            ($outputItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            ($distItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Refusing to clean an output directory outside the project dist folder."
        }
        Remove-Item -LiteralPath $outputItem.FullName -Recurse -Force
    }
    New-Item -ItemType Directory -Path $appDirectory -Force | Out-Null
    Copy-Item -Path (Join-Path $flutterRelease "*") -Destination $appDirectory -Recurse -Force
    Move-Item -LiteralPath (Join-Path $appDirectory "lashary_fbmarketsuite_frontend.exe") -Destination (Join-Path $appDirectory "OmniSeller.exe")
    New-Item -ItemType Directory -Path (Join-Path $appDirectory "backend") -Force | Out-Null
    Copy-Item -LiteralPath $backendExe -Destination (Join-Path $appDirectory "backend\Lashary.Backend.exe") -Force

    # Drop a stamp file so the bundled Python sidecar can detect a "first
    # launch after upgrade" path and pre-create the SQLite database before
    # the Flutter frontend asks for the snapshot.
    Set-Content -LiteralPath (Join-Path $appDirectory "backend\package_version.txt") -Value $packageVersion -Encoding UTF8

    # The end user receives a private frozen backend, not loose Python source
    # and does not need Python installed or present on PATH.
    $plainSource = @(
        Get-ChildItem -LiteralPath $appDirectory -Recurse -File -Filter "*.py" -ErrorAction SilentlyContinue
    )
    if ($plainSource.Count -gt 0) {
        throw "Release protection check failed: proprietary .py source files were found in the distribution."
    }

    # Export public client identifiers only. Never place the source .env or
    # GOOGLE_OAUTH_CLIENT_SECRET in a release.
    $sourceEnv = Join-Path $projectRoot ".env"
    if (-not (Test-Path -LiteralPath $sourceEnv)) {
        throw "Public Firebase configuration cannot be generated because .env is missing."
    }
    $safeKeys = @(
        "FIREBASE_API_KEY", "FIREBASE_PROJECT_ID", "FIREBASE_AUTH_DOMAIN", "GOOGLE_OAUTH_CLIENT_ID"
    )
    $values = @{}
    foreach ($line in Get-Content -LiteralPath $sourceEnv) {
        if ($line -match '^\s*([^#=]+?)\s*=\s*(.*)\s*$') {
            $key = $Matches[1].Trim()
            if ($safeKeys -contains $key) {
                $values[$key] = $Matches[2].Trim()
            }
        }
    }
    if ([string]::IsNullOrWhiteSpace($values["FIREBASE_API_KEY"])) {
        throw "FIREBASE_API_KEY is missing; refusing to produce a broken installer."
    }
    $publicConfig = [ordered]@{
        app_env = "PRODUCTION"
        api_key = $values["FIREBASE_API_KEY"]
        project_id = $values["FIREBASE_PROJECT_ID"]
        auth_domain = $values["FIREBASE_AUTH_DOMAIN"]
        google_oauth_client_id = $values["GOOGLE_OAUTH_CLIENT_ID"]
    }
    $publicConfig | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $appDirectory "firebase_public.json") -Encoding UTF8
    Copy-Item -LiteralPath (Join-Path $appDirectory "firebase_public.json") -Destination (Join-Path $appDirectory "backend\firebase_public.json") -Force

    # Hand the resolved version through to the Inno Setup script so Add/Remove
    # Programs reflects the same number that the sidecar reports.
    $env:LASHARY_INSTALLER_VERSION = $packageVersion
    $env:OMNISELLER_INSTALLER_VERSION = $packageVersion

    & (Join-Path $PSScriptRoot "build_installer.ps1")
    if ($LASTEXITCODE -ne 0) {
        throw "Installer build failed with exit code $LASTEXITCODE."
    }
    & (Join-Path $PSScriptRoot "build_installer.ps1") -UpdateOnly
    if ($LASTEXITCODE -ne 0) {
        throw "Update installer build failed with exit code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$flutterRelease = Join-Path $projectRoot "flutter_frontend\build\windows\x64\runner\Release"
$backendExe = Join-Path $projectRoot "dist\Lashary.Backend.exe"
$appDirectory = Join-Path $projectRoot "dist\OmniSeller"
$packageVersion = "2.0.0"

Write-Host "Assembling dist\OmniSeller..."
if (Test-Path -LiteralPath $appDirectory) {
    Remove-Item -LiteralPath $appDirectory -Recurse -Force
}
New-Item -ItemType Directory -Path $appDirectory -Force | Out-Null
Copy-Item -Path (Join-Path $flutterRelease "*") -Destination $appDirectory -Recurse -Force
Move-Item -LiteralPath (Join-Path $appDirectory "lashary_fbmarketsuite_frontend.exe") -Destination (Join-Path $appDirectory "OmniSeller.exe") -Force
New-Item -ItemType Directory -Path (Join-Path $appDirectory "backend") -Force | Out-Null
Copy-Item -LiteralPath $backendExe -Destination (Join-Path $appDirectory "backend\Lashary.Backend.exe") -Force
Set-Content -LiteralPath (Join-Path $appDirectory "backend\package_version.txt") -Value $packageVersion -Encoding UTF8

$sourceEnv = Join-Path $projectRoot ".env"
$safeKeys = @("FIREBASE_API_KEY", "FIREBASE_PROJECT_ID", "FIREBASE_AUTH_DOMAIN", "GOOGLE_OAUTH_CLIENT_ID")
$values = @{}
foreach ($line in Get-Content -LiteralPath $sourceEnv) {
    if ($line -match '^\s*([^#=]+?)\s*=\s*(.*)\s*$') {
        $key = $Matches[1].Trim()
        if ($safeKeys -contains $key) {
            $values[$key] = $Matches[2].Trim()
        }
    }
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

Write-Host "OmniSeller directory assembled successfully!"
Get-ChildItem -Path $appDirectory

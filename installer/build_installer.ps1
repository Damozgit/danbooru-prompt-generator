# Build the Inno Setup installer using ISCC.exe
# Usage: Open PowerShell in the project root and run: .\installer\build_installer.ps1
$ErrorActionPreference = 'Stop'

$iss = Join-Path $PSScriptRoot 'DanbooruPromptGenerator.iss'
$innoExe = $env:ProgramFiles + '\Inno Setup 6\ISCC.exe'
if (-not (Test-Path $innoExe)) {
    Write-Host "ISCC.exe not found at '$innoExe'. Make sure Inno Setup is installed and ISCC.exe is on your PATH." -ForegroundColor Yellow
    Write-Host "If ISCC.exe is on PATH, set environment variable PATH accordingly or pass its path via -ISCC parameter." -ForegroundColor Yellow
    exit 1
}

# Ensure the EXE exists
$exe = Join-Path $PSScriptRoot '..\dist\Danbooru Prompt Generator.exe'
if (-not (Test-Path $exe)) {
    Write-Host "Built EXE not found at '$exe'. Run the PyInstaller build first (see PACKAGING.md)." -ForegroundColor Red
    exit 2
}

# Run ISCC
& "$innoExe" "$iss"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ISCC failed with exit code $LASTEXITCODE" -ForegroundColor Red
    exit $LASTEXITCODE
}

Write-Host "Installer build completed. Output is in 'installer_output'." -ForegroundColor Green

# Optional: sign the generated installer if signing info is available
$installerPath = Join-Path $PSScriptRoot '..\installer_output\DanbooruPromptGeneratorInstaller.exe'
if (Test-Path $installerPath) {
    if ($env:SIGN_CERT_PFX -or $env:SIGN_CERT_BASE64) {
        Write-Host "Signing installer as SIGN_CERT_PFX/SIGN_CERT_BASE64 environment variables are present..."
        # If base64 content provided, write temp.pfx
        $tempPfx = $null
        if ($env:SIGN_CERT_BASE64) {
            $tempPfx = Join-Path $PSScriptRoot '..\installer\temp_sign_cert.pfx'
            [IO.File]::WriteAllBytes($tempPfx, [Convert]::FromBase64String($env:SIGN_CERT_BASE64))
        }
        if ($env:SIGN_CERT_PFX) {
            $pfx = $env:SIGN_CERT_PFX
        } else {
            $pfx = $tempPfx
        }
        $pw = $env:SIGN_CERT_PASSWORD
        & "$PSScriptRoot\sign_release.ps1" -Files @($installerPath) -PfxPath $pfx -PfxPassword $pw
        if ($tempPfx -and (Test-Path $tempPfx)) { Remove-Item $tempPfx -Force }
    }
} else {
    Write-Host "Installer executable not found at expected path: $installerPath" -ForegroundColor Yellow
}


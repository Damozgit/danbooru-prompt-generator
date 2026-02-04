<#
Sign an executable (or multiple files) using signtool.

Usage examples:
  # Sign installer (PFX file):
  .\sign_release.ps1 -Files @('installer_output\DanbooruPromptGeneratorInstaller.exe') -PfxPath 'C:\path\to\cert.pfx' -PfxPassword 'password' -TimestampUrl 'http://timestamp.digicert.com'

  # Sign using base64 PFX from CI secrets:
  $b64 = $env:SIGN_CERT_BASE64
  [IO.File]::WriteAllBytes('temp.pfx', [Convert]::FromBase64String($b64))
  .\sign_release.ps1 -Files @('dist\Danbooru Prompt Generator.exe') -PfxPath '.\temp.pfx' -PfxPassword $env:SIGN_CERT_PASSWORD -TimestampUrl 'http://timestamp.digicert.com'
#>
param(
    [Parameter(Mandatory=$true)]
    [string[]]$Files,

    [string]$PfxPath,
    [string]$PfxPassword,

    [string]$SubjectName,

    [string]$TimestampUrl = 'http://timestamp.digicert.com'
)

function Fail([string]$msg) {
    Write-Host $msg -ForegroundColor Red
    exit 1
}

# Check for signtool
$signTool = Get-Command signtool -ErrorAction SilentlyContinue
if (-not $signTool) {
    Fail "signtool not found in PATH. Install Windows SDK or ensure signtool.exe is available."
}

# Which signing mode?
$usePfx = [bool]$PfxPath
$useSubject = [bool]$SubjectName
if (-not ($usePfx -or $useSubject)) {
    Fail "Either -PfxPath (a .pfx file) or -SubjectName (certificate subject in store) must be provided."
}

foreach ($f in $Files) {
    if (-not (Test-Path $f)) {
        Fail "File not found: $f"
    }

    if ($usePfx) {
        Write-Host "Signing $f with PFX $PfxPath ..."
        $pw = if ($PfxPassword) { " /p `"$PfxPassword`"" } else { "" }
        $cmd = "signtool sign /fd SHA256 /a /f `"$PfxPath`" $pw /tr $TimestampUrl /td SHA256 `"$f`""
    } else {
        Write-Host "Signing $f using certificate in store with subject '$SubjectName' ..."
        $cmd = "signtool sign /fd SHA256 /n `"$SubjectName`" /tr $TimestampUrl /td SHA256 `"$f`""
    }
    Write-Host $cmd
    $proc = Start-Process -FilePath signtool -ArgumentList $cmd -NoNewWindow -Wait -PassThru
    if ($proc.ExitCode -ne 0) {
        Fail "signtool failed for $f with exit code $($proc.ExitCode)"
    }
    Write-Host "Signed $f"
}

Write-Host "All files signed successfully." -ForegroundColor Green

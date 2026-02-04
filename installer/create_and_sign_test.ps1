$ErrorActionPreference = 'Stop'
$pwd = 'TestPassword123!'
try {
    $cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject 'CN=Danbooru Prompt Generator (test)' -KeyExportPolicy Exportable -NotAfter (Get-Date).AddYears(1) -CertStoreLocation Cert:\CurrentUser\My
    $sec = ConvertTo-SecureString -String $pwd -Force -AsPlainText
    Export-PfxCertificate -Cert $cert -FilePath '.\installer\test_sign_cert.pfx' -Password $sec
    Write-Host "Created PFX at installer\test_sign_cert.pfx Thumbprint: $($cert.Thumbprint)"

    $signtool = Get-Command signtool -ErrorAction SilentlyContinue
    if ($signtool) {
        Write-Host 'signtool found — signing with signtool'
        & signtool sign /fd SHA256 /a /f '.\installer\test_sign_cert.pfx' /p $pwd /tr http://timestamp.digicert.com /td SHA256 '.\dist\Danbooru Prompt Generator.exe'
        Write-Host "signtool exit code: $LASTEXITCODE"
    } else {
        Write-Host 'signtool not found — importing cert and using Set-AuthenticodeSignature'
        Import-PfxCertificate -FilePath '.\installer\test_sign_cert.pfx' -Password $sec -CertStoreLocation Cert:\CurrentUser\My | Out-Null
        $c = Get-ChildItem Cert:\CurrentUser\My | Where-Object { $_.Subject -like '*Danbooru Prompt Generator (test)*' } | Select-Object -First 1
        if ($null -ne $c) {
            $sig = Set-AuthenticodeSignature -FilePath '.\dist\Danbooru Prompt Generator.exe' -Certificate $c -TimestampServer 'http://timestamp.digicert.com'
            Write-Host "Set-AuthenticodeSignature status: $($sig.Status) - $($sig.StatusMessage)"
        } else {
            Write-Host 'Certificate not found in store'
        }
    }
} catch {
    Write-Host "Error: $_"
    exit 1
}

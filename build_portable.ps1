# Create a portable ZIP containing the built EXE and supporting files
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Definition
$exe = Join-Path $root 'dist\Danbooru Prompt Generator.exe'
if (-not (Test-Path $exe)) { Write-Host "Executable not found at $exe. Build first." -ForegroundColor Red; exit 1 }
$out = Join-Path $root 'dist\DanbooruPromptGenerator-portable.zip'
# Files to include
$files = @($exe, (Join-Path $root 'templates'))
# Remove existing portable zip
if (Test-Path $out) { Remove-Item $out }
# Use Compress-Archive; include templates recursively
Write-Host "Creating portable archive: $out"
Compress-Archive -Path $files -DestinationPath $out -Force
Write-Host "Portable archive created at $out" -ForegroundColor Green

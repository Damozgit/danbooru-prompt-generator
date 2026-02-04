# Build standalone executable (onefile) for Windows using PyInstaller
# Run this in PowerShell: .\build.ps1
# Ensure you have installed requirements: pip install -r requirements.txt





# Place a 256x256 (or multi-size) .ico file at assets\app.ico to include it automatically.
$iconArg = ""
if (Test-Path ".\assets\app.ico") {
  $iconArg = "--icon .\assets\app.ico"
  Write-Host "Using icon: assets\app.ico"
} else {
  Write-Host "No icon found at assets\app.ico; building without custom icon."
}

npyinstaller --noconsole --onefile --name "Danbooru Prompt Generator" $iconArg --add-data "templates;templates" gui_app.py

nWrite-Host "Build completed. The executable will be in the 'dist' folder."
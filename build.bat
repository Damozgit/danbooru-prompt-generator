@echo off
REM Build standalone executable (onefile) for Windows using PyInstaller
REM Make sure you have installed requirements: pip install -r requirements.txt







REM Place a 256x256 (or multi-size) .ico file at assets\app.ico to include it automatically.
SET ICON_ARG=
IF EXIST "assets\app.ico" (
  SET ICON_ARG=--icon "assets\app.ico"
  echo Using icon: assets\app.ico
) ELSE (
  echo No icon found in assets\app.ico; building without custom icon.
)

pyinstaller --noconsole --onefile --name "Danbooru Prompt Generator" %ICON_ARG% --add-data "templates;templates" gui_app.py

echo Build completed. The executable will be in the "dist" folder.
echo Example: dist\"Danbooru Prompt Generator".exe
pause
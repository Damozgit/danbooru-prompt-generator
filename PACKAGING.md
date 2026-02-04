# Packaging (Windows)

This project already includes a native GUI built with **PySide6** (`gui_app.py`). To produce a single, double-clickable executable on Windows, use **PyInstaller**.

Quick steps:

1. Install dependencies (recommended in a venv):
   pip install -r requirements.txt

2. Build (simple):
   - Double-click `build.bat` or run `.uild.ps1` from PowerShell.
   - This runs PyInstaller in `--onefile --noconsole` mode and bundles the `templates` folder.

Notes:
- When the app is packaged, user-writable files (cache, templates saved by the app, and history) are stored in `%APPDATA%\DanbooruPromptGenerator` on Windows. When running from source, files are stored in the project directory.
- To include a custom icon: place your `.ico` file at `assets\app.ico` (multi-resolution ICOs are recommended, e.g., 256x256 and 64x64 embedded). The build scripts will automatically include it. Alternatively, you can still pass `--icon youricon.ico` manually to the PyInstaller command.
- To create a Windows installer (.exe), install **Inno Setup 6** (https://jrsoftware.org/isinfo.php) and then:
  1. Build the application EXE first: run `build.bat` or `build.ps1` (this produces `dist\Danbooru Prompt Generator.exe`).
  2. Optionally create a portable ZIP: `powershell -File build_portable.ps1` (produces `dist\DanbooruPromptGenerator-portable.zip`).
  3. Run the installer builder: `powershell -File installer\build_installer.ps1` (this uses Inno Setup's `ISCC.exe`).
  4. Output: the installer `.exe` will be written to `installer_output\` (filename `DanbooruPromptGeneratorInstaller.exe`).

  Notes & optional steps:
  - Ensure `ISCC.exe` (Inno Setup compiler) is installed under `C:\Program Files\Inno Setup 6\ISCC.exe` or is on your PATH.
  - To sign the generated installer and EXE using a PFX certificate, use the helper `installer\sign_release.ps1` or provide a base64-encoded PFX and password via environment variables when running `installer\build_installer.ps1` (see `installer\sign_release.ps1` for usage). In CI you can set `SIGN_CERT_BASE64` and `SIGN_CERT_PASSWORD` as secrets and the `release` workflow will attempt to sign artifacts.
  - Test the installer in a clean VM to verify file locations and registry/uninstall entries. See `VM_TESTING.md` for recommended steps and a test checklist.
  - Use ImageMagick: `magick convert icon-256.png -resize 64x64 icon-64.png -resize 32x32 icon-32.png icon.ico`.
  - Or use the included Python helper (requires `Pillow`): `python tools/generate_icon.py source.png` (this writes `assets\app.ico`).

Troubleshooting:
- If the generated EXE fails to run, try building without `--onefile` to inspect bundled files:
  pyinstaller --noconsole --name "Danbooru Prompt Generator" --add-data "templates;templates" gui_app.py
- Check `dist/` and `build/` folders and read the PyInstaller output for missing modules.


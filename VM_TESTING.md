# VM Testing Guide (Windows)

This document lists recommended steps to test the generated installer in a clean Windows VM (Hyper-V or VirtualBox).

Basic manual steps:
1. Create a new Windows 10/11 VM (64-bit) using Hyper-V, VirtualBox, or your preferred provider.
2. Boot the VM and install Guest Additions / Integration Services as appropriate so you can copy files into the VM (or attach an ISO).
3. Copy `installer_output\DanbooruPromptGeneratorInstaller.exe` into the VM (use shared folders, RDP clipboard, or USB).
4. Run the installer with defaults. You can run interactively or silently:
   - Interactive: double-click the EXE and follow the prompts.
   - Silent (useful for automated testing): run `DanbooruPromptGeneratorInstaller.exe /VERYSILENT /NORESTART` from an elevated PowerShell prompt.
5. After installation completes, verify:
   - The program is present in Start Menu or installed folder (`C:\Program Files\Danbooru Prompt Generator`).
   - Launch the app and make sure it runs without errors.
   - Create a prompt and confirm `%APPDATA%\DanbooruPromptGenerator` contains cache/history files when used.
6. Uninstall the app via Control Panel or `unins000.exe` in the application folder.

Optional Hyper-V quick test template (requires Hyper-V enabled):
- Create a new VM and attach an ISO with Windows install media; after provisioning, install Guest Services to enable `Copy-VMFile`.
- Use `Copy-VMFile` to place the installer in `C:\Users\Public\Downloads\` and use `Start-Process` remotely (or via WinRM/Invoke-Command) to execute the installer with `/VERYSILENT`.

Notes:
- Always test in a clean VM snapshot so you can revert easily.
- If you intend to test installer signing validation, ensure the VM has the needed trust chain for your timestamping and signing CA.

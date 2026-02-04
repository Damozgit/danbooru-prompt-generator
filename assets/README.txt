Place a Windows .ico file here named `app.ico` to include a custom app icon in the build.

Recommendations:
- Use a multi-resolution ICO that contains at least 256x256, 64x64, 48x48, and 32x32 sizes for best results.
- You can create an .ico from a PNG using online converters or tools like ImageMagick:
  magick convert icon-256.png -resize 64x64 icon-64.png -resize 32x32 icon-32.png icon.ico

When `assets\app.ico` exists, the build scripts (`build.bat` and `build.ps1`) will automatically include it.

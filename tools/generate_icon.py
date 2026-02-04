"""Simple helper to generate a multi-size Windows .ico using Pillow.

Usage:
  python tools/generate_icon.py source.png

It will create `assets/app.ico` with sizes 256, 64, 48, 32.
"""
from PIL import Image
import sys
import os

if len(sys.argv) < 2:
    print("Usage: python tools/generate_icon.py <source.png>")
    sys.exit(1)

src = sys.argv[1]
if not os.path.exists(src):
    print("Source file not found:", src)
    sys.exit(1)

out_dir = os.path.join(os.path.dirname(__file__), '..', 'assets')
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, 'app.ico')

sizes = [(256,256),(64,64),(48,48),(32,32)]
img = Image.open(src).convert('RGBA')
# Create resized copies
icons = [img.resize(s, Image.LANCZOS) for s in sizes]
# Save as multi-icon
icons[0].save(out_path, format='ICO', sizes=[s for s in sizes])
print('Wrote', out_path)

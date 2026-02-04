import os
import sys

# Ensure project root is on sys.path so tests can import application modules
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Force Qt to run in offscreen mode during tests (CI friendly)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

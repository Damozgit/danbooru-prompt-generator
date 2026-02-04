"""Automated UI test for autocomplete behavior in gui_app.MainWindow.

Simulates typing 'cat', waits for the completer popup, presses comma, and verifies the input becomes 'cat, '.
Exits with code 0 on success, non-zero on failure.
"""
import sys
import time
import os
# Ensure project root is on sys.path when running the script from the tools/ directory
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

# Import application code
from gui_app import MainWindow


def main():
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()

    # Ensure deterministic completion list
    tags = ["cat", "catgirl", "castle", "dog"]
    win._update_tag_model(tags)

    # Focus the tags input and type 'cat'
    win.tags_input.setFocus()
    QTest.keyClicks(win.tags_input, "cat")

    # Wait briefly for the completer to complete and show popup
    QTest.qWait(300)

    popup = win.tag_completer.popup()
    if not popup.isVisible():
        print("FAIL: completer popup not visible after typing 'cat'")
        return 2

    # Press comma to accept completion + separator
    QTest.keyPress(win.tags_input, Qt.Key_Comma)
    QTest.qWait(100)

    final = win.tags_input.text()
    expected = "cat, "
    if final != expected:
        print(f"FAIL: expected '{expected}', got '{final}'")
        return 3

    print("PASS: comma accepted completion correctly ->", repr(final))
    return 0


if __name__ == '__main__':
    code = main()
    sys.exit(code)

import pytest
import time
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from gui_app import MainWindow


@pytest.fixture
def app(qtbot):
    w = MainWindow()
    w.show()
    qtbot.addWidget(w)
    return w


def test_unicode_normalization(qtbot, app):
    # Include a unicode-tag with accent; typing ASCII equivalent should match
    tags = ["café", "cache", "cafeteria", "dog"]
    app._update_tag_model(tags)
    app.tags_input.setFocus()
    QTest.keyClicks(app.tags_input, "cafe")
    qtbot.wait(300)
    assert app.tag_completer.popup().isVisible(), "Completer popup should be visible for 'cafe'"
    # Ensure the accented item is presented among suggestions
    popup = app.tag_completer.popup()
    model = popup.model()
    items = [model.index(i, 0).data() for i in range(model.rowCount())]
    assert "café" in items
    # Accept with Tab and ensure the accepted text is one of the suggestions followed by a space
    QTest.keyPress(app.tags_input, Qt.Key_Tab)
    qtbot.wait(100)
    assert app.tags_input.text().rstrip() in items
    assert app.tags_input.text().endswith(" ")


def test_large_tag_list_performance(qtbot, app):
    # Generate a large tag list and ensure popup appears quickly for an obvious match
    N = 2000
    tags = [f"tag{i}" for i in range(N)]
    tags.append("specialtag")
    app._update_tag_model(tags)
    app.tags_input.setFocus()

    start = time.perf_counter()
    QTest.keyClicks(app.tags_input, "spec")
    # Wait until popup visible or timeout (800ms)
    qtbot.waitUntil(lambda: app.tag_completer.popup().isVisible(), timeout=800)
    elapsed = (time.perf_counter() - start) * 1000
    # sanity: popup must appear within 800ms and preferably much faster
    assert elapsed < 800, f"Popup too slow: {elapsed:.0f}ms"
    assert app.tag_completer.popup().isVisible()

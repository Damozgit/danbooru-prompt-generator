import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from gui_app import MainWindow


@pytest.fixture
def app(qtbot):
    w = MainWindow()
    w.show()
    qtbot.addWidget(w)
    return w


def test_accent_and_prefix_priority(qtbot, app):
    # Provide tags where 'café' should rank before 'cafeteria' when typing 'cafe'
    tags = ["cafeteria", "café", "cache", "cat"]
    app._update_tag_model(tags)
    app.tags_input.setFocus()
    QTest.keyClicks(app.tags_input, "cafe")
    qtbot.wait(300)
    popup = app.tag_completer.popup()
    assert popup.isVisible(), "Popup should be visible"

    model = popup.model()
    items = [model.index(i, 0).data() for i in range(model.rowCount())]
    # first item should be the exact match 'café' (preferred), second 'cafeteria'
    assert items[0] == "café"
    assert items[1] == "cafeteria"

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from gui_app import MainWindow


@pytest.fixture
def app(qtbot):
    w = MainWindow()
    w.show()
    qtbot.addWidget(w)
    return w


def _simulate_and_accept(qtbot, win, text, key):
    win._update_tag_model(["cat", "catgirl", "castle", "dog"])
    win.tags_input.setFocus()
    QTest.keyClicks(win.tags_input, text)
    qtbot.wait(300)
    assert win.tag_completer.popup().isVisible(), "Completer popup should be visible"
    QTest.keyPress(win.tags_input, key)
    qtbot.wait(100)


def test_accept_with_comma(qtbot, app):
    _simulate_and_accept(qtbot, app, "cat", Qt.Key_Comma)
    assert app.tags_input.text() == "cat, "


def test_accept_with_semicolon(qtbot, app):
    _simulate_and_accept(qtbot, app, "cat", Qt.Key_Semicolon)
    assert app.tags_input.text() == "cat; "


def test_accept_with_tab(qtbot, app):
    _simulate_and_accept(qtbot, app, "cat", Qt.Key_Tab)
    assert app.tags_input.text() == "cat "


def test_accept_with_enter(qtbot, app):
    _simulate_and_accept(qtbot, app, "cat", Qt.Key_Return)
    assert app.tags_input.text() == "cat "


def test_multi_token_accept_comma(qtbot, app):
    # Start with a previous token and accept a completion for the next token with comma
    app.tags_input.setText("cat ")
    app.tags_input.setCursorPosition(len(app.tags_input.text()))
    _simulate_and_accept(qtbot, app, "do", Qt.Key_Comma)
    assert app.tags_input.text() == "cat dog, "


def test_separator_already_present(qtbot, app):
    # When a separator already exists, new token should be appended with its own separator
    app.tags_input.setText("cat, ")
    app.tags_input.setCursorPosition(len(app.tags_input.text()))
    _simulate_and_accept(qtbot, app, "ca", Qt.Key_Comma)
    assert app.tags_input.text() == "cat, cat, "


def test_popup_close_with_esc(qtbot, app):
    # Esc should close the popup and leave the text unchanged
    app._update_tag_model(["cat", "dog"])
    app.tags_input.setFocus()
    QTest.keyClicks(app.tags_input, "cat")
    qtbot.wait(200)
    assert app.tag_completer.popup().isVisible()
    QTest.keyPress(app.tags_input, Qt.Key_Escape)
    qtbot.wait(50)
    assert not app.tag_completer.popup().isVisible()


def test_comma_without_popup_inserts_comma(qtbot, app):
    # If no popup is visible, pressing comma should insert a comma at the cursor
    app._update_tag_model([])  # empty model -> no popup
    app.tags_input.setFocus()
    QTest.keyClicks(app.tags_input, "cat")
    qtbot.wait(100)
    assert not app.tag_completer.popup().isVisible()
    QTest.keyPress(app.tags_input, Qt.Key_Comma)
    qtbot.wait(50)
    assert app.tags_input.text() == "cat,"

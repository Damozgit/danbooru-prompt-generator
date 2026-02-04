"""gui_app.py

Native desktop GUI using PySide6 that calls prompt_generator functions directly.

Run:
  pip install -r requirements.txt
  python gui_app.py

"""
from __future__ import annotations

import json
import time
from typing import Optional
import traceback
import unicodedata

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QCheckBox,
    QPushButton,
    QTextEdit,
    QListWidget,
    QFileDialog,
    QMessageBox,
    QCompleter,
)
from PySide6.QtCore import Qt, QObject, Signal, QThread, QStringListModel, QEvent
from PySide6.QtGui import QClipboard

from prompt_generator import (
    preview_tags,
    generate_prompt,
    load_templates,
    add_template,
    load_history,
    append_history,
    clear_history,
    load_cache,
    fetch_posts,
    collect_tags,
    save_cache,
)


class Worker(QObject):
    finished = Signal(object)

    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            res = self.fn(*self.args, **self.kwargs)
            self.finished.emit({"ok": True, "result": res})
        except Exception as e:
            self.finished.emit({"ok": False, "error": str(e), "trace": traceback.format_exc()})


class MainWindow(QMainWindow):
    # Signal used to ensure thread results are handled in the main (GUI) thread
    result_ready = Signal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Prompt Generator")
        self.resize(1000, 700)

        # connect the signal once to a handler that will run in the GUI thread
        self.result_ready.connect(self._handle_thread_result)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout()
        central.setLayout(root)

        left = QVBoxLayout()
        form = QFormLayout()

        self.num_tags = QSpinBox()
        self.num_tags.setMinimum(1)
        self.num_tags.setMaximum(30)
        self.num_tags.setValue(6)
        form.addRow("Num tags:", self.num_tags)

        self.limit = QSpinBox()
        self.limit.setMinimum(1)
        self.limit.setMaximum(200)
        self.limit.setValue(100)
        form.addRow("Fetch limit:", self.limit)

        self.tags_input = QLineEdit()
        form.addRow("Additional tags:", self.tags_input)

        # --- Auto-complete setup for tags ------------------------------------------------
        self.tag_model = QStringListModel([])
        self.tag_completer = QCompleter(self.tag_model, self)
        self.tag_completer.setCaseSensitivity(Qt.CaseInsensitive)
        # Allow substring matching for more forgiving suggestions
        try:
            self.tag_completer.setFilterMode(Qt.MatchContains)
        except Exception:
            # Older Qt versions may not support setFilterMode; fallback to default
            pass
        # Do not let the completer auto-insert the whole line; we handle insertion to replace only current token
        self.tag_completer.activated.connect(self.on_completer_activated)
        # We do not call setCompleter on the QLineEdit so we can control the token replacement logic
        self.tags_input.textEdited.connect(self.on_tags_edited)

        # Start indexing tags from cache or fetch in background
        self.load_tag_index()

        # Keyboard hints for tag entry
        self.tags_hint = QLabel("Tip: Press Tab or Enter to accept a suggestion; Esc to close suggestions.")
        self.tags_hint.setStyleSheet("color: gray; font-size: 11px")
        form.addRow("", self.tags_hint)

        # Install event filter so we can accept suggestions via keyboard
        self.tags_input.installEventFilter(self)

        self.only_explicit = QCheckBox("Only explicit")
        self.safe = QCheckBox("Safe (exclude explicit/questionable)")
        self.strict = QCheckBox("Strict mode (lock required tags)")
        form.addRow(self.only_explicit)
        form.addRow(self.safe)
        form.addRow(self.strict)

        self.template_select = QLineEdit()
        self.template_select.setPlaceholderText("Optional template (use {tags})")
        form.addRow("Template:", self.template_select)

        tpl_box = QHBoxLayout()
        self.new_template = QLineEdit()
        self.new_template.setPlaceholderText("Add template, e.g. 'A portrait of {tags}'")
        self.add_template_btn = QPushButton("Add Template")
        self.add_template_btn.clicked.connect(self.on_add_template)
        tpl_box.addWidget(self.new_template)
        tpl_box.addWidget(self.add_template_btn)
        form.addRow(tpl_box)

        left.addLayout(form)

        btns = QHBoxLayout()
        self.preview_btn = QPushButton("Preview Tags")
        self.preview_btn.clicked.connect(self.on_preview)
        self.generate_btn = QPushButton("Generate Prompt")
        self.generate_btn.clicked.connect(self.on_generate)
        btns.addWidget(self.preview_btn)
        btns.addWidget(self.generate_btn)
        left.addLayout(btns)

        self.preview_label = QLabel("Preview: (tags will appear here)")
        self.preview_label.setWordWrap(True)
        left.addWidget(self.preview_label)

        left.addStretch()

        root.addLayout(left, 2)

        right = QVBoxLayout()

        top_wrap = QHBoxLayout()
        self.result = QTextEdit()
        self.result.setReadOnly(False)
        top_wrap.addWidget(self.result, 3)

        side = QVBoxLayout()
        self.copy_btn = QPushButton("Copy Prompt")
        self.copy_btn.clicked.connect(self.on_copy)
        side.addWidget(self.copy_btn)

        self.refresh_history_btn = QPushButton("Refresh History")
        self.refresh_history_btn.clicked.connect(self.load_history)
        side.addWidget(self.refresh_history_btn)

        self.clear_history_btn = QPushButton("Clear History")
        self.clear_history_btn.clicked.connect(self.on_clear_history)
        side.addWidget(self.clear_history_btn)

        self.save_history_btn = QPushButton("Save History As...")
        self.save_history_btn.clicked.connect(self.on_save_history)
        side.addWidget(self.save_history_btn)

        side.addStretch()
        top_wrap.addLayout(side, 1)

        right.addLayout(top_wrap, 3)

        right.addWidget(QLabel("History (double-click to copy)"))
        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self.on_history_double)
        right.addWidget(self.history_list, 2)

        root.addLayout(right, 3)

        # Initially load templates & history
        self.load_templates()
        self.load_history()

    def set_busy(self, busy: bool):
        self.preview_btn.setEnabled(not busy)
        self.generate_btn.setEnabled(not busy)
        self.add_template_btn.setEnabled(not busy)

    def run_in_thread(self, fn, *args, callback=None, **kwargs):
        """Run `fn` in a worker thread and ensure `callback` is executed in the GUI thread.

        We relay the worker's finished signal through `self.result_ready` to guarantee
        the result handler runs in the main thread (avoids creating QObjects across threads).
        """
        self.set_busy(True)
        thread = QThread()
        worker = Worker(fn, *args, **kwargs)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)

        # Relay worker.finished into the main thread via the MainWindow signal
        def _relay(res, w=worker, t=thread, cb=callback):
            # payload includes callback and thread/worker references for cleanup
            self.result_ready.emit((res, cb, w, t))

        worker.finished.connect(_relay)
        thread.start()

    def _handle_thread_result(self, payload):
        """Handle results relayed from worker threads (executed in GUI thread)."""
        res, callback, worker, thread = payload
        self.set_busy(False)
        if callback:
            try:
                callback(res)
            except Exception as e:
                QMessageBox.critical(self, "Worker callback error", str(e))
        # cleanup
        try:
            worker.deleteLater()
        except Exception:
            pass
        try:
            thread.quit()
            # connect to auto-delete to avoid blocking the GUI event loop
            thread.finished.connect(thread.deleteLater)
        except Exception:
            pass

    def on_preview(self):
        # ensure UI remains responsive while preview runs
        num = int(self.num_tags.value())
        limit = int(self.limit.value())
        only_explicit = self.only_explicit.isChecked()
        safe = self.safe.isChecked()
        tags = self.tags_input.text().strip() or None
        strict = self.strict.isChecked()

        def cb(res):
            if not res.get("ok"):
                QMessageBox.critical(self, "Preview error", res.get("error", "Unknown"))
                return
            picked = res.get("result")
            self.preview_label.setText("Preview: " + ", ".join(picked))

        self.run_in_thread(preview_tags, num, limit, only_explicit, safe, tags, 3600, strict, callback=cb)

    def on_generate(self):
        num = int(self.num_tags.value())
        limit = int(self.limit.value())
        only_explicit = self.only_explicit.isChecked()
        safe = self.safe.isChecked()
        tags = self.tags_input.text().strip() or None
        strict = self.strict.isChecked()
        template = self.template_select.text().strip() or None

        def cb(res):
            if not res.get("ok"):
                QMessageBox.critical(self, "Generate error", res.get("error", "Unknown"))
                return
            prompt = res.get("result")
            self.result.setPlainText(prompt)
            # Record history
            entry = {
                "prompt": prompt,
                "timestamp": int(time.time()),
                "options": {
                    "num_tags": num,
                    "limit": limit,
                    "only_explicit": only_explicit,
                    "safe": safe,
                    "tags": tags,
                    "template": template,
                    "strict": strict,
                },
            }
            try:
                append_history(entry)
            except Exception:
                pass
            self.load_history()

        self.run_in_thread(generate_prompt, num, limit, only_explicit, safe, tags, 3600, template, strict, callback=cb)

    def on_add_template(self):
        tpl = self.new_template.text().strip()
        if not tpl:
            return
        try:
            add_template(tpl)
            QMessageBox.information(self, "Template", "Template added.")
            self.new_template.setText("")
            self.load_templates()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def load_templates(self):
        try:
            t = load_templates()
            # Display first template as placeholder
            if t:
                self.template_select.setPlaceholderText(t[0])
        except Exception:
            pass

    def load_history(self):
        try:
            self.history_list.clear()
            h = load_history()
            for entry in reversed(h[-200:]):
                ts = entry.get("timestamp")
                tstr = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)) if ts else ""
                text = f"{tstr} — {entry.get('prompt')[:200]}"
                self.history_list.addItem(text)
        except Exception as e:
            QMessageBox.critical(self, "History load error", str(e))

    def on_history_double(self, item):
        txt = item.text()
        QApplication.clipboard().setText(txt)
        QMessageBox.information(self, "Copied", "History entry copied to clipboard")

    def on_copy(self):
        txt = self.result.toPlainText()
        if txt:
            QApplication.clipboard().setText(txt)

    # ----------------------- Tag auto-complete helpers ------------------------------
    def load_tag_index(self):
        """Load tags from cache (fast) or fetch in background if not cached."""
        try:
            cache = load_cache(ttl=3600)
            if cache is not None and cache.get("tags"):
                tags = sorted([t for t in cache["tags"].keys() if t])
                self._update_tag_model(tags)
            else:
                # fetch full index in background
                self.run_in_thread(self._fetch_tags, 200, callback=self._on_tags_indexed)
        except Exception:
            pass

    def _fetch_tags(self, limit: int = 200):
        # Called in worker thread
        posts = fetch_posts(limit=limit)
        c = collect_tags(posts)
        # persist cache for quicker subsequent loads
        try:
            save_cache(dict(c))
        except Exception:
            pass
        return sorted([t for t in c.keys() if t])

    def _on_tags_indexed(self, res):
        if not res.get("ok"):
            return
        tags = res.get("result") or []
        self._update_tag_model(tags)

    def _update_tag_model(self, tags: list):
        # Update the QStringListModel used by the completer (runs in GUI thread)
        try:
            # Keep a master copy of all tags (for normalized matching)
            # and a simple order index to preserve source ordering (e.g., frequency)
            self.full_tag_list = list(tags)
            self.tag_order = {t: i for i, t in enumerate(self.full_tag_list)}
            self.tag_model.setStringList(tags)
            # Ensure the completer uses the main model by default
            try:
                self.tag_completer.setModel(self.tag_model)
            except Exception:
                pass
        except Exception:
            pass

    def _normalize(self, s: str) -> str:
        """Normalize string for comparison: NFKD, remove diacritics, lower-case."""
        if not s:
            return ""
        nfkd = unicodedata.normalize("NFKD", s)
        return "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn").lower()

    def on_tags_edited(self, text: str):
        # Determine the token under edit (last whitespace-separated token)
        token = (text.split()[-1]) if text and text.strip() else ""
        if not token:
            # close popup by resetting completer to main model
            try:
                self.tag_completer.popup().hide()
                self.tag_completer.setModel(self.tag_model)
            except Exception:
                pass
            return

        # Filter candidates by normalized substring match to support accents/unicode
        try:
            token_norm = self._normalize(token)
            all_tags = getattr(self, "full_tag_list", []) or []

            # Build raw candidate list where token appears in normalized tag
            raw_candidates = [t for t in all_tags if token_norm in self._normalize(t)]

            # Rank candidates: exact normalized equality (best), then normalized startswith, then substring
            def _score(t):
                tn = self._normalize(t)
                if tn == token_norm:
                    priority = 0
                elif tn.startswith(token_norm):
                    priority = 1
                else:
                    priority = 2
                # secondary sort by original tag order (preserves frequency/order)
                return (priority, self.tag_order.get(t, 0))

            candidates = sorted(raw_candidates, key=_score)
            # Keep list reasonably sized for popup performance
            candidates = candidates[:200]

            # fallback to original behavior if no candidates found
            if not candidates:
                # show default filtered view by using prefix matching on main model
                self.tag_completer.setModel(self.tag_model)
                self.tag_completer.setCompletionPrefix(token)
            else:
                # use a temporary model with only the candidates so popup shows relevant items quickly
                temp_model = QStringListModel(candidates)
                self._current_completion_model = temp_model  # keep reference to avoid GC
                self.tag_completer.setModel(temp_model)
                # clear completionPrefix so unicode/matching candidates are shown regardless of diacritics
                self.tag_completer.setCompletionPrefix("")
            # Temporarily set the completer's widget so it will position popup correctly
            self.tag_completer.setWidget(self.tags_input)
            self.tag_completer.complete()
        except Exception:
            pass

    def on_completer_activated(self, completion: str, suffix: str = " "):
        """Replace the current token (after the last whitespace) with the selected completion.

        `suffix` allows callers to append a different separator (e.g., ", " when user presses comma).
        """
        cur = self.tags_input.text()
        parts = cur.rsplit(" ", 1)
        if len(parts) == 1:
            new = completion + suffix
        else:
            new = parts[0] + " " + completion + suffix
        self.tags_input.setText(new)
        # move focus back to input and place cursor at end
        self.tags_input.setFocus()
        self.tags_input.setCursorPosition(len(new))

    def on_clear_history(self):
        if QMessageBox.question(self, "Clear history", "Are you sure you want to clear history?") != QMessageBox.Yes:
            return
        try:
            clear_history()
            self.load_history()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def eventFilter(self, obj, event):
        """Intercept key presses on the tags input to support Tab/Enter acceptance, comma to accept+add separator, and Esc to close."""
        if obj is self.tags_input and event.type() == QEvent.KeyPress:
            key = event.key()
            popup_visible = False
            try:
                popup_visible = self.tag_completer.popup().isVisible()
            except Exception:
                pass

            if popup_visible and (key == Qt.Key_Tab or key == Qt.Key_Return or key == Qt.Key_Enter):
                # Accept current completion if available
                try:
                    comp = self.tag_completer.currentCompletion()
                except Exception:
                    comp = None
                if not comp:
                    try:
                        comp = self.tag_completer.popup().currentIndex().data()
                    except Exception:
                        comp = None
                if comp:
                    self.on_completer_activated(comp)
                    return True

            # Accept with comma and append ", " as separator
            if popup_visible and key == Qt.Key_Comma:
                try:
                    comp = self.tag_completer.currentCompletion()
                except Exception:
                    comp = None
                if not comp:
                    try:
                        comp = self.tag_completer.popup().currentIndex().data()
                    except Exception:
                        comp = None
                if comp:
                    self.on_completer_activated(comp, suffix=", ")
                    return True

            # Accept with semicolon and append "; " as separator
            if popup_visible and key == Qt.Key_Semicolon:
                try:
                    comp = self.tag_completer.currentCompletion()
                except Exception:
                    comp = None
                if not comp:
                    try:
                        comp = self.tag_completer.popup().currentIndex().data()
                    except Exception:
                        comp = None
                if comp:
                    self.on_completer_activated(comp, suffix="; ")
                    return True

            if popup_visible and key == Qt.Key_Escape:
                try:
                    self.tag_completer.popup().hide()
                except Exception:
                    pass
                return True
        return super().eventFilter(obj, event)

    def on_save_history(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save history", "prompt_history.json", "JSON Files (*.json);;All Files (*)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(load_history(), f, ensure_ascii=False, indent=2)
            QMessageBox.information(self, "Saved", f"History saved to {path}")
        except Exception as e:
            QMessageBox.critical(self, "Save error", str(e))


def main():
    app = QApplication([])
    win = MainWindow()
    win.show()
    app.exec()


if __name__ == "__main__":
    main()

import os
import sys

import markdown
from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction, QKeySequence, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class LiteMDEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Lite Markdown Editor")
        self.resize(1200, 760)

        self.current_file = None
        self.last_saved_content = ""
        self.autosave_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".lite_md_autosave.md")

        self._build_ui()
        self._bind_actions()
        self._load_default_text()
        self._try_restore_autosave()
        self.last_saved_content = self.editor.toPlainText()
        self.render_preview()

        self.autosave_timer = QTimer(self)
        self.autosave_timer.timeout.connect(self._do_autosave)
        self.autosave_timer.start(5000)

    def _build_ui(self):
        central = QWidget(self)
        root = QVBoxLayout(central)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        toolbar_row1 = QHBoxLayout()
        toolbar_row2 = QHBoxLayout()

        self.btn_open = QPushButton("打开 MD")
        self.btn_open.clicked.connect(self.open_md_file)
        toolbar_row1.addWidget(self.btn_open)

        self.btn_save = QPushButton("保存")
        self.btn_save.clicked.connect(self.save_md_file)
        toolbar_row1.addWidget(self.btn_save)

        self.btn_save_as = QPushButton("另存为")
        self.btn_save_as.clicked.connect(self.save_as_md_file)
        toolbar_row1.addWidget(self.btn_save_as)

        self.file_label = QLabel("未打开文件")
        toolbar_row1.addWidget(self.file_label, 1)

        self.btn_insert_paragraph = QPushButton("分段")
        self.btn_insert_paragraph.clicked.connect(lambda: self.insert_snippet("<p>\n</p>"))
        toolbar_row2.addWidget(self.btn_insert_paragraph)

        self.btn_insert_image = QPushButton("插入图片链接")
        self.btn_insert_image.clicked.connect(
            lambda: self.insert_snippet(
                "<p style=\"text-align:center;\">\n"
                "    <img src=\"https://img.expreview.com/review/2026/04/v150/tit.jpg\" width=\"100%\"/>\n"
                "</p>"
            )
        )
        toolbar_row2.addWidget(self.btn_insert_image)

        self.btn_insert_h1 = QPushButton("分段标题")
        self.btn_insert_h1.clicked.connect(lambda: self.insert_snippet("<h1></h1>"))
        toolbar_row2.addWidget(self.btn_insert_h1)

        self.btn_insert_h2 = QPushButton("分段小标题")
        self.btn_insert_h2.clicked.connect(lambda: self.insert_snippet("<h2></h2>"))
        toolbar_row2.addWidget(self.btn_insert_h2)
        toolbar_row2.addStretch(1)

        root.addLayout(toolbar_row1)
        root.addLayout(toolbar_row2)

        splitter = QSplitter()
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("在这里输入 Markdown...")
        self.editor.textChanged.connect(self._on_text_changed)

        self.preview = QTextEdit()
        self.preview.setReadOnly(True)

        splitter.addWidget(self.editor)
        splitter.addWidget(self.preview)
        splitter.setSizes([600, 600])
        root.addWidget(splitter, 1)

        self.setCentralWidget(central)

    def _bind_actions(self):
        save_action = QAction(self)
        save_action.setShortcut(QKeySequence.Save)
        save_action.triggered.connect(self.save_md_file)
        self.addAction(save_action)

        open_action = QAction(self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self.open_md_file)
        self.addAction(open_action)

    def _load_default_text(self):
        default_md = (
            "# 欢迎使用 Lite Markdown Editor\n\n"
            "这是一个可独立运行的 Markdown 编辑器。\n\n"
            "## 功能\n"
            "- 实时预览\n"
            "- 打开 `.md` 文件\n"
            "- 保存 / 另存为 `.md`\n\n"
            "> 左侧编辑，右侧实时渲染。\n\n"
            "```python\nprint('Hello Markdown')\n```\n"
        )
        self.editor.setPlainText(default_md)

    def _set_file_label(self):
        self.file_label.setText(os.path.abspath(self.current_file) if self.current_file else "未打开文件")

    def _on_text_changed(self):
        self.render_preview()

    def _do_autosave(self):
        content = self.editor.toPlainText()
        if not content.strip():
            return
        try:
            with open(self.autosave_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
        except OSError:
            return

    def _try_restore_autosave(self):
        if not os.path.exists(self.autosave_path):
            return
        try:
            with open(self.autosave_path, "r", encoding="utf-8") as f:
                draft = f.read()
        except OSError:
            return
        if not draft.strip():
            return
        if draft == self.editor.toPlainText():
            return
        if QMessageBox.question(self, "恢复草稿", "检测到自动保存草稿，是否恢复？") == QMessageBox.Yes:
            self.editor.setPlainText(draft)

    def open_md_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "打开 Markdown 文件",
            "",
            "Markdown (*.md);;Text (*.txt);;All Files (*)",
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = f.read()
        except UnicodeDecodeError:
            with open(path, "r", encoding="gbk", errors="replace") as f:
                data = f.read()
        except OSError as e:
            QMessageBox.critical(self, "打开失败", f"无法读取文件:\n{e}")
            return

        self.editor.setPlainText(data)
        self.current_file = path
        self.last_saved_content = data
        self._set_file_label()
        self.render_preview()

    def save_md_file(self):
        if not self.current_file:
            self.save_as_md_file()
            return
        self._save_to_path(self.current_file)

    def save_as_md_file(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "另存为 Markdown 文件",
            "",
            "Markdown (*.md);;Text (*.txt);;All Files (*)",
        )
        if not path:
            return
        if not path.lower().endswith((".md", ".txt")):
            path += ".md"
        if self._save_to_path(path):
            self.current_file = path
            self._set_file_label()

    def _save_to_path(self, path: str) -> bool:
        content = self.editor.toPlainText()
        try:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
        except OSError as e:
            QMessageBox.critical(self, "保存失败", f"无法写入文件:\n{e}")
            return False
        self.last_saved_content = content
        return True

    def insert_snippet(self, snippet: str):
        cursor = self.editor.textCursor()
        cursor.insertText(snippet)
        self.editor.setTextCursor(cursor)
        self.editor.setFocus()
        self.render_preview()

    def render_preview(self):
        md = self.editor.toPlainText()
        html_body = markdown.markdown(md, extensions=["fenced_code", "tables", "nl2br", "sane_lists"])
        html_page = (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<style>"
            "body{font-family:'Segoe UI','Microsoft YaHei',sans-serif;padding:12px;line-height:1.75;color:#1f2937;}"
            "h1,h2,h3{line-height:1.35;margin:0.7em 0 0.45em;}"
            "p{margin:0.5em 0;}"
            "code{background:#f3f4f6;border-radius:4px;padding:0.1em 0.35em;font-family:Consolas,monospace;}"
            "pre{background:#111827;color:#e5e7eb;border-radius:8px;padding:10px;overflow:auto;}"
            "pre code{background:transparent;padding:0;color:inherit;}"
            "blockquote{border-left:4px solid #c7d2fe;padding-left:10px;color:#475569;margin-left:0;}"
            "img{max-width:100%;height:auto;display:block;}"
            "table{border-collapse:collapse;}"
            "th,td{border:1px solid #e5e7eb;padding:6px 8px;}"
            "</style></head><body>"
            + html_body
            + "</body></html>"
        )
        self.preview.setHtml(html_page)

    def closeEvent(self, event):
        self._do_autosave()
        current = self.editor.toPlainText()
        if current != self.last_saved_content:
            choice = QMessageBox.question(
                self,
                "退出确认",
                "内容已修改，是否先保存？",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
                QMessageBox.Yes,
            )
            if choice == QMessageBox.Cancel:
                event.ignore()
                return
            if choice == QMessageBox.Yes:
                if not self.current_file:
                    path, _ = QFileDialog.getSaveFileName(
                        self,
                        "另存为 Markdown 文件",
                        "",
                        "Markdown (*.md);;Text (*.txt);;All Files (*)",
                    )
                    if not path:
                        event.ignore()
                        return
                    if not path.lower().endswith((".md", ".txt")):
                        path += ".md"
                    if not self._save_to_path(path):
                        event.ignore()
                        return
                    self.current_file = path
                    self._set_file_label()
                else:
                    if not self._save_to_path(self.current_file):
                        event.ignore()
                        return
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = LiteMDEditor()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

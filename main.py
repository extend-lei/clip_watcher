import sys
import platform
from PySide6.QtWidgets import (
    QApplication, QSystemTrayIcon, QMenu, QStyle,
    QWidget, QLabel, QVBoxLayout
)
from PySide6.QtCore import QTimer, Qt, QPropertyAnimation, QRect

SYSTEM = platform.system()

# ================== Toast 组件 ==================

_toasts = []


class Toast(QWidget):
    def __init__(self, message: str, duration: int = 3000):
        # 顶层 + 无边框 + 置顶
        flags = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        super().__init__(None, flags)

        # 允许透明
        self.setAttribute(Qt.WA_TranslucentBackground)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        label = QLabel(message)
        label.setStyleSheet("""
            QLabel {
                color: white;
                padding: 10px 16px;
                font-size: 13px;
            }
        """)

        layout.addWidget(label)

        self.setStyleSheet("""
            QWidget {
                background-color: rgba(40, 40, 40, 230);
                border-radius: 10px;
            }
        """)

        self.duration = duration
        self._anim = None

    def show_toast(self):
        global _toasts

        screen = QApplication.primaryScreen().availableGeometry()
        self.adjustSize()

        # 👉 先放在屏幕中间（为了确保你能看到）
        x = screen.x() + (screen.width() - self.width()) // 2
        y = screen.y() + (screen.height() - self.height()) // 2 + 100

        self.setGeometry(x, y, self.width(), self.height())

        self.show()
        self.raise_()

        _toasts.append(self)

        QTimer.singleShot(self.duration, self.fade_out)

    def fade_out(self):
        geo = self.geometry()
        anim = QPropertyAnimation(self, b"geometry")
        anim.setDuration(250)
        anim.setStartValue(geo)
        anim.setEndValue(QRect(geo.x(), geo.y() + 10, geo.width(), geo.height()))
        anim.finished.connect(self.close_toast)
        anim.start()
        self._anim = anim

    def close_toast(self):
        global _toasts
        if self in _toasts:
            _toasts.remove(self)
        self.close()


# ================== 剪贴板监控 ==================


class ClipboardWatcher:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("ClipboardWatcher")
        self.app.setQuitOnLastWindowClosed(False)

        # 托盘
        icon = self.app.style().standardIcon(QStyle.SP_ComputerIcon)
        self.tray = QSystemTrayIcon(icon)
        self.tray.setToolTip("剪贴板监控器")

        menu = QMenu()
        quit_action = menu.addAction("退出")
        quit_action.triggered.connect(self.app.quit)
        self.tray.setContextMenu(menu)
        self.tray.show()

        # 剪贴板
        self.clipboard = self.app.clipboard()
        self.last_text = None

        # 轮询
        self.timer = QTimer()
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.check_clipboard)
        self.timer.start()

    def check_clipboard(self):
        text = self.clipboard.text()

        if text == self.last_text:
            return

        self.last_text = text
        print("剪贴板变化：", repr(text))

        if not text:
            return

        if self.match_logic(text):
            result = self.process_text(text)
            self.show_notification("剪贴板已处理", result)

    def match_logic(self, text: str) -> bool:
        text = text.strip()
        return text.startswith("http://") or text.startswith("https://")

    def process_text(self, text: str) -> str:
        return f"检测到链接：{text}"

    def show_notification(self, title: str, message: str):
        if len(message) > 80:
            message = message[:80] + "..."
        Toast(f"{title}\n{message}", duration=4000).show_toast()

    def run(self):
        sys.exit(self.app.exec())


if __name__ == "__main__":
    watcher = ClipboardWatcher()
    watcher.run()

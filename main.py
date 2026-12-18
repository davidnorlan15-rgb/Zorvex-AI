
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QLabel,
    QProgressBar,
    QFrame,
)

from app.core.config import APP_NAME
from app.ui.modern_shell import ModernMainWindow
from app.ui.dialogs.account_dialog import AccountDialog


class ScreenFittedAccountDialog(AccountDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumSize(0, 0)

        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.timeout.connect(self.fit_to_screen)

    def showEvent(self, event):
        super().showEvent(event)
        self._fit_timer.start(120)

    def fit_to_screen(self):
        screen = self.screen() or QApplication.primaryScreen()

        if screen is None:
            return

        area = screen.availableGeometry()

        width = min(620, area.width() - 40)
        height = min(740, area.height() - 50)

        self.resize(width, height)

        frame = self.frameGeometry()
        frame.moveCenter(area.center())
        self.move(frame.topLeft())

        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        self._fit_timer.stop()
        super().closeEvent(event)


class StartupScreen(QWidget):

    def __init__(self):
        super().__init__()

        self.progress_value = 0
        self.main_window = None
        self.account_dialog = None

        self.loading_messages = [
            "Initializing Zorvex AI...",
            "Preparing your workspace...",
            "Loading AI components...",
            "Checking local services...",
            "Preparing your account...",
            "Almost ready...",
        ]

        self.setWindowTitle(APP_NAME)
        self.setFixedSize(570, 350)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        self.build_ui()
        self.center_window()

        self.loading_timer = QTimer(self)
        self.loading_timer.setInterval(45)
        self.loading_timer.timeout.connect(self.update_progress)

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.card = QFrame()
        self.card.setObjectName("startupCard")

        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(45, 38, 45, 35)
        layout.setSpacing(12)

        brand = QLabel("ZORVEX")
        brand.setObjectName("startupBrand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("ARTIFICIAL INTELLIGENCE")
        subtitle.setObjectName("startupSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        company = QLabel("NOLTRIX GROUP")
        company.setObjectName("startupCompany")
        company.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status_label = QLabel(self.loading_messages[0])
        self.status_label.setObjectName("startupStatus")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("startupProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(7)

        self.percentage_label = QLabel("0%")
        self.percentage_label.setObjectName("startupPercentage")
        self.percentage_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addStretch()
        layout.addWidget(brand)
        layout.addWidget(subtitle)
        layout.addSpacing(8)
        layout.addWidget(company)
        layout.addStretch()
        layout.addWidget(self.status_label)
        layout.addSpacing(5)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.percentage_label)

        root.addWidget(self.card)

        self.setStyleSheet("""
            QWidget {
                background: #0B1020;
                font-family: "Segoe UI";
            }

            QFrame#startupCard {
                background: #10192B;
                border: 1px solid #31557C;
                border-radius: 20px;
            }

            QLabel#startupBrand {
                color: #55A8FF;
                font-size: 36px;
                font-weight: 900;
                letter-spacing: 9px;
            }

            QLabel#startupSubtitle {
                color: #A8CFFF;
                font-size: 10px;
                font-weight: 600;
                letter-spacing: 4px;
            }

            QLabel#startupCompany {
                color: #8196B4;
                font-size: 9px;
                font-weight: 600;
                letter-spacing: 3px;
            }

            QLabel#startupStatus {
                color: #C8D8ED;
                font-size: 10px;
            }

            QLabel#startupPercentage {
                color: #8CA9CB;
                font-size: 9px;
            }

            QProgressBar#startupProgress {
                background: #203653;
                border: none;
                border-radius: 3px;
            }

            QProgressBar#startupProgress::chunk {
                background: #3695F5;
                border-radius: 3px;
            }
        """)

    def center_window(self):
        screen = QApplication.primaryScreen()

        if screen:
            frame = self.frameGeometry()
            frame.moveCenter(screen.availableGeometry().center())
            self.move(frame.topLeft())

    def start(self):
        self.show()
        self.raise_()
        self.activateWindow()
        QTimer.singleShot(150, self.loading_timer.start)

    def update_progress(self):
        self.progress_value += 1

        self.progress_bar.setValue(self.progress_value)
        self.percentage_label.setText(f"{self.progress_value}%")

        message_index = min(
            self.progress_value // 17,
            len(self.loading_messages) - 1,
        )

        self.status_label.setText(
            self.loading_messages[message_index]
        )

        if self.progress_value >= 100:
            self.loading_timer.stop()
            QTimer.singleShot(350, self.open_account_flow)

    def open_account_flow(self):
        self.hide()

        self.account_dialog = ScreenFittedAccountDialog()
        self.account_dialog.exec()

        account = self.account_dialog.current_account

        if not account:
            QApplication.instance().quit()
            return

        self.open_main_window(account)

    def open_main_window(self, account):
        self.main_window = ModernMainWindow()

        self.main_window.account_manager.current_account = account
        self.main_window.account_manager.update_sidebar()

        self.main_window.show()

        QApplication.instance().setQuitOnLastWindowClosed(True)


def main():
    app = QApplication(sys.argv)

    app.setApplicationName(APP_NAME)
    app.setOrganizationName("NoltrixGroup")
    app.setFont(QFont("Segoe UI", 10))
    app.setQuitOnLastWindowClosed(False)

    startup = StartupScreen()
    startup.start()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

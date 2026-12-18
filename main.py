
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
from app.ui.main_window import MainWindow
from app.ui.dialogs.account_dialog import AccountDialog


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

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
        )

        self.build_ui()
        self.center_window()

        self.loading_timer = QTimer(self)
        self.loading_timer.setInterval(45)
        self.loading_timer.timeout.connect(
            self.update_progress
        )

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

        self.status_label = QLabel(
            self.loading_messages[0]
        )
        self.status_label.setObjectName("startupStatus")
        self.status_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("startupProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(7)

        self.percentage_label = QLabel("0%")
        self.percentage_label.setObjectName(
            "startupPercentage"
        )
        self.percentage_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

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
                background: #10111d;
                font-family: "Segoe UI";
            }

            QFrame#startupCard {
                background-color: #10111d;
                border: 1px solid #34304f;
                border-radius: 20px;
            }

            QLabel#startupBrand {
                color: #ffffff;
                font-size: 36px;
                font-weight: 800;
                letter-spacing: 9px;
            }

            QLabel#startupSubtitle {
                color: #a78bfa;
                font-size: 10px;
                font-weight: 600;
                letter-spacing: 4px;
            }

            QLabel#startupCompany {
                color: #77798c;
                font-size: 9px;
                font-weight: 600;
                letter-spacing: 3px;
            }

            QLabel#startupStatus {
                color: #c5c3d5;
                font-size: 10px;
            }

            QLabel#startupPercentage {
                color: #8b83aa;
                font-size: 9px;
            }

            QProgressBar#startupProgress {
                background-color: #29263a;
                border: none;
                border-radius: 3px;
            }

            QProgressBar#startupProgress::chunk {
                background-color: #8b5cf6;
                border-radius: 3px;
            }
        """)

    def center_window(self):
        screen = QApplication.primaryScreen()

        if screen:
            geometry = screen.availableGeometry()
            self.move(
                geometry.center() - self.rect().center()
            )

    def start(self):
        self.show()
        self.raise_()
        self.activateWindow()

        QTimer.singleShot(
            150,
            self.loading_timer.start
        )

    def update_progress(self):
        self.progress_value += 1

        self.progress_bar.setValue(
            self.progress_value
        )

        self.percentage_label.setText(
            f"{self.progress_value}%"
        )

        message_index = min(
            self.progress_value // 17,
            len(self.loading_messages) - 1,
        )

        self.status_label.setText(
            self.loading_messages[message_index]
        )

        if self.progress_value >= 100:
            self.loading_timer.stop()

            QTimer.singleShot(
                350,
                self.open_account_flow
            )

    def open_account_flow(self):
        self.hide()

        self.account_dialog = AccountDialog()
        self.account_dialog.exec()

        account = self.account_dialog.current_account

        if not account:
            QApplication.instance().quit()
            return

        self.open_main_window(account)

    def open_main_window(self, account):
        self.main_window = MainWindow()

        self.main_window.account_manager.current_account = account
        self.main_window.account_manager.update_sidebar()

        self.main_window.show()
        self.main_window.raise_()
        self.main_window.activateWindow()

        QApplication.instance().setQuitOnLastWindowClosed(
            True
        )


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

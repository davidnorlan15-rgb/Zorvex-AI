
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
from app.ui.design_system import install_design_system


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
        self.setFixedSize(590, 370)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        self.build_ui()
        self.center_window()

        self.loading_timer = QTimer(self)
        self.loading_timer.setInterval(35)
        self.loading_timer.timeout.connect(self.update_progress)

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.card = QFrame()
        self.card.setObjectName("startupCard")

        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(48, 42, 48, 38)
        layout.setSpacing(13)

        symbol = QLabel("Z")
        symbol.setObjectName("startupSymbol")
        symbol.setAlignment(Qt.AlignmentFlag.AlignCenter)

        brand = QLabel("ZORVEX")
        brand.setObjectName("startupBrand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("55 BRAINS. ONE INTELLIGENCE.")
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
        layout.addWidget(symbol)
        layout.addWidget(brand)
        layout.addWidget(subtitle)
        layout.addSpacing(7)
        layout.addWidget(company)
        layout.addStretch()
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.percentage_label)

        root.addWidget(self.card)

        self.setStyleSheet("""
            QWidget {
                background: #080F1D;
                color: #EDF5FF;
                font-family: "Segoe UI";
            }

            QFrame#startupCard {
                background: #0D192B;
                border: 1px solid #244568;
                border-radius: 22px;
            }

            QLabel#startupSymbol {
                color: #63B9FF;
                font-size: 42px;
                font-weight: 900;
            }

            QLabel#startupBrand {
                color: #F5F9FF;
                font-size: 35px;
                font-weight: 900;
                letter-spacing: 8px;
            }

            QLabel#startupSubtitle {
                color: #63B9FF;
                font-size: 9px;
                font-weight: 800;
                letter-spacing: 3px;
            }

            QLabel#startupCompany {
                color: #7189A8;
                font-size: 9px;
                font-weight: 700;
                letter-spacing: 3px;
            }

            QLabel#startupStatus {
                color: #B7CBE2;
                font-size: 10px;
            }

            QLabel#startupPercentage {
                color: #78BFFF;
                font-size: 9px;
            }

            QProgressBar#startupProgress {
                background: #1A2C43;
                border: none;
                border-radius: 3px;
            }

            QProgressBar#startupProgress::chunk {
                background: #399CF0;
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
        QTimer.singleShot(120, self.loading_timer.start)

    def update_progress(self):
        self.progress_value = min(100, self.progress_value + 1)

        self.progress_bar.setValue(self.progress_value)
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
            QTimer.singleShot(300, self.open_account_flow)

    def open_account_flow(self):
        self.hide()

        self.account_dialog = AccountDialog()

        # Keep the standard Windows title bar and window controls.
        self.account_dialog.setWindowFlag(
            Qt.WindowType.FramelessWindowHint,
            False,
        )
        self.account_dialog.showMaximized()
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

        # Native Windows minimise, maximise and close buttons.
        self.main_window.setWindowFlag(
            Qt.WindowType.FramelessWindowHint,
            False,
        )

        QApplication.instance().setQuitOnLastWindowClosed(True)

        self.main_window.showMaximized()
        self.main_window.raise_()
        self.main_window.activateWindow()


def main():
    app = QApplication(sys.argv)

    app.setApplicationName(APP_NAME)
    app.setOrganizationName("NoltrixGroup")
    app.setFont(QFont("Segoe UI", 10))
    app.setQuitOnLastWindowClosed(False)

    install_design_system(app)

    startup = StartupScreen()
    startup.start()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

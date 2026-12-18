
import sys
import cv2

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QCheckBox,
    QComboBox,
    QGroupBox,
    QMessageBox,
    QFrame,
)

from app.core.gestures.gesture_config import GestureConfig


class GestureSettingsDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.config = GestureConfig()

        self.setWindowTitle("Zorvex Desktop Control Settings")
        self.setMinimumSize(620, 680)
        self.resize(680, 740)

        self.setStyleSheet("""
            QDialog {
                background-color: #10121a;
                color: #f1f2f8;
                font-family: Segoe UI;
            }

            QLabel {
                color: #e6e8f0;
                font-size: 13px;
            }

            QLabel#title {
                font-size: 23px;
                font-weight: 700;
                color: #ffffff;
            }

            QLabel#subtitle {
                color: #9299ad;
                font-size: 12px;
            }

            QGroupBox {
                background-color: #181b27;
                border: 1px solid #292e40;
                border-radius: 12px;
                margin-top: 14px;
                padding: 18px 14px 14px 14px;
                font-size: 14px;
                font-weight: 600;
                color: #b9a5ff;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 5px;
            }

            QCheckBox {
                spacing: 10px;
                color: #e6e8f0;
                font-size: 13px;
                padding: 5px;
            }

            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 5px;
                border: 1px solid #555c72;
                background-color: #222638;
            }

            QCheckBox::indicator:checked {
                background-color: #9270ff;
                border-color: #9270ff;
            }

            QSlider::groove:horizontal {
                height: 6px;
                background: #30364a;
                border-radius: 3px;
            }

            QSlider::sub-page:horizontal {
                background: #9270ff;
                border-radius: 3px;
            }

            QSlider::handle:horizontal {
                background: #ffffff;
                width: 16px;
                margin: -5px 0;
                border-radius: 8px;
            }

            QComboBox {
                background-color: #222638;
                border: 1px solid #363d54;
                border-radius: 7px;
                padding: 9px;
                color: white;
                min-width: 180px;
            }

            QComboBox QAbstractItemView {
                background-color: #222638;
                color: white;
                selection-background-color: #7254d6;
            }

            QPushButton {
                background-color: #282d40;
                border: 1px solid #3a4159;
                border-radius: 8px;
                padding: 10px 18px;
                color: white;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #363d55;
            }

            QPushButton#saveButton {
                background-color: #7958e8;
                border: none;
            }

            QPushButton#saveButton:hover {
                background-color: #896cf0;
            }

            QFrame#separator {
                background-color: #292e40;
                max-height: 1px;
            }
        """)

        self.build_ui()
        self.load_settings()
        self.scan_cameras()
        self.center_window()

    def center_window(self):
        screen = QGuiApplication.primaryScreen()

        if screen is None:
            return

        available = screen.availableGeometry()

        x = available.x() + (
            available.width() - self.width()
        ) // 2

        y = available.y() + (
            available.height() - self.height()
        ) // 2

        self.move(x, y)

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 24, 26, 24)
        root.setSpacing(15)

        header = QVBoxLayout()

        title = QLabel("Desktop Control")
        title.setObjectName("title")

        subtitle = QLabel(
            "Configure how Zorvex interacts with your Windows desktop."
        )
        subtitle.setObjectName("subtitle")

        header.addWidget(title)
        header.addWidget(subtitle)

        root.addLayout(header)

        self.status_label = QLabel("SETTINGS READY")
        self.status_label.setStyleSheet("""
            background-color: #202b2b;
            color: #75dfb0;
            border-radius: 7px;
            padding: 9px;
            font-weight: 700;
        """)

        root.addWidget(self.status_label)

        cursor_group = QGroupBox("Cursor Control")
        cursor_layout = QVBoxLayout(cursor_group)

        sensitivity_row = QHBoxLayout()

        sensitivity_label = QLabel("Cursor sensitivity")
        self.sensitivity_value = QLabel("1.00x")

        sensitivity_row.addWidget(sensitivity_label)
        sensitivity_row.addStretch()
        sensitivity_row.addWidget(self.sensitivity_value)

        self.sensitivity_slider = QSlider(
            Qt.Orientation.Horizontal
        )
        self.sensitivity_slider.setRange(20, 200)
        self.sensitivity_slider.valueChanged.connect(
            self.update_sensitivity_label
        )

        cursor_layout.addLayout(sensitivity_row)
        cursor_layout.addWidget(self.sensitivity_slider)

        root.addWidget(cursor_group)

        gesture_group = QGroupBox("Gesture Configuration")
        gesture_layout = QVBoxLayout(gesture_group)

        self.cursor_check = QCheckBox(
            "Pointing finger — Move cursor"
        )
        self.click_check = QCheckBox(
            "Pinch — Click"
        )
        self.scroll_check = QCheckBox(
            "Two fingers — Scroll"
        )
        self.switch_check = QCheckBox(
            "Closed fist — Switch application"
        )

        for checkbox in (
            self.cursor_check,
            self.click_check,
            self.scroll_check,
            self.switch_check
        ):
            gesture_layout.addWidget(checkbox)

        root.addWidget(gesture_group)

        camera_group = QGroupBox("Camera")
        camera_layout = QVBoxLayout(camera_group)

        camera_row = QHBoxLayout()

        self.camera_combo = QComboBox()

        self.scan_button = QPushButton("Scan cameras")
        self.scan_button.clicked.connect(self.scan_cameras)

        camera_row.addWidget(self.camera_combo, 1)
        camera_row.addWidget(self.scan_button)

        camera_layout.addLayout(camera_row)
        root.addWidget(camera_group)

        safety_group = QGroupBox("Startup and Safety")
        safety_layout = QVBoxLayout(safety_group)

        self.start_paused_check = QCheckBox(
            "Start desktop control in paused mode"
        )

        self.emergency_check = QCheckBox(
            "Enable emergency mouse-corner stop"
        )

        safety_layout.addWidget(self.start_paused_check)
        safety_layout.addWidget(self.emergency_check)

        safety_note = QLabel(
            "The emergency stop is triggered by moving the mouse "
            "to the top-left screen corner."
        )
        safety_note.setWordWrap(True)
        safety_note.setObjectName("subtitle")

        safety_layout.addWidget(safety_note)
        root.addWidget(safety_group)

        root.addStretch()

        separator = QFrame()
        separator.setObjectName("separator")
        root.addWidget(separator)

        button_row = QHBoxLayout()

        self.reset_button = QPushButton("Restore defaults")
        self.reset_button.clicked.connect(self.restore_defaults)

        self.cancel_button = QPushButton("Close")
        self.cancel_button.clicked.connect(self.reject)

        self.save_button = QPushButton("Save settings")
        self.save_button.setObjectName("saveButton")
        self.save_button.clicked.connect(self.save_settings)

        button_row.addWidget(self.reset_button)
        button_row.addStretch()
        button_row.addWidget(self.cancel_button)
        button_row.addWidget(self.save_button)

        root.addLayout(button_row)

    def load_settings(self):
        settings = self.config.settings

        self.sensitivity_slider.setValue(
            int(settings.get("sensitivity", 1.0) * 100)
        )

        gestures = settings.get("enabled_gestures", {})

        self.cursor_check.setChecked(
            gestures.get("cursor", True)
        )
        self.click_check.setChecked(
            gestures.get("click", True)
        )
        self.scroll_check.setChecked(
            gestures.get("scroll", True)
        )
        self.switch_check.setChecked(
            gestures.get("app_switch", True)
        )

        self.start_paused_check.setChecked(
            settings.get("start_paused", True)
        )

        self.emergency_check.setChecked(
            settings.get("emergency_stop", True)
        )

    def update_sensitivity_label(self, value):
        self.sensitivity_value.setText(
            f"{value / 100:.2f}x"
        )

    def scan_cameras(self):
        previous_index = self.config.get(
            "camera_index", 0
        )

        self.camera_combo.clear()

        found = []

        for index in range(5):
            camera = cv2.VideoCapture(
                index,
                cv2.CAP_DSHOW
            )

            if camera.isOpened():
                found.append(index)

            camera.release()

        if not found:
            self.camera_combo.addItem(
                "Default camera (index 0)", 0
            )
        else:
            for index in found:
                self.camera_combo.addItem(
                    f"Camera {index}", index
                )

        selected = self.camera_combo.findData(
            previous_index
        )

        if selected >= 0:
            self.camera_combo.setCurrentIndex(selected)

    def restore_defaults(self):
        defaults = self.config.copy_defaults()

        self.sensitivity_slider.setValue(
            int(defaults["sensitivity"] * 100)
        )

        gestures = defaults["enabled_gestures"]

        self.cursor_check.setChecked(gestures["cursor"])
        self.click_check.setChecked(gestures["click"])
        self.scroll_check.setChecked(gestures["scroll"])
        self.switch_check.setChecked(gestures["app_switch"])

        self.start_paused_check.setChecked(
            defaults["start_paused"]
        )

        self.emergency_check.setChecked(
            defaults["emergency_stop"]
        )

        self.status_label.setText(
            "DEFAULT VALUES RESTORED — SAVE TO APPLY"
        )

    def save_settings(self):
        try:
            self.config.settings["sensitivity"] = (
                self.sensitivity_slider.value() / 100
            )

            self.config.settings["enabled_gestures"] = {
                "cursor": self.cursor_check.isChecked(),
                "click": self.click_check.isChecked(),
                "scroll": self.scroll_check.isChecked(),
                "app_switch": self.switch_check.isChecked()
            }

            self.config.settings["start_paused"] = (
                self.start_paused_check.isChecked()
            )

            self.config.settings["emergency_stop"] = (
                self.emergency_check.isChecked()
            )

            camera_index = self.camera_combo.currentData()

            if camera_index is not None:
                self.config.settings["camera_index"] = int(
                    camera_index
                )

            self.config.save()

            self.status_label.setText(
                "SETTINGS SAVED — RESTART DESKTOP CONTROL TO APPLY"
            )

        except (OSError, ValueError, TypeError) as error:
            QMessageBox.critical(
                self,
                "Save failed",
                f"Could not save settings:\n{error}"
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = GestureSettingsDialog()
    window.show()

    sys.exit(app.exec())

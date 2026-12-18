
from PySide6.QtWidgets import QComboBox, QPushButton

from app.core.ai.model_manager import (
    OllamaError,
    OllamaModelManager,
)


class ModelSelector:

    def __init__(self, main_window):
        self.window = main_window
        self.manager = OllamaModelManager(timeout=4)

        self.combo = QComboBox()
        self.combo.setObjectName("modelSelector")
        self.combo.setMinimumWidth(190)
        self.combo.setMaximumWidth(260)

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setObjectName("modelRefreshButton")

        self.centre_button = QPushButton("Model Centre")
        self.centre_button.setObjectName("modelCentreButton")
        self.centre_button.clicked.connect(self.open_model_centre)

        self.cloud_button = QPushButton("Cloud AI")
        self.cloud_button.setObjectName("cloudAICentreButton")
        self.cloud_button.clicked.connect(self.open_cloud_centre)

        header = self.window.header.layout()
        index = header.indexOf(self.window.clear_button)

        if index < 0:
            index = header.count() - 1

        header.insertWidget(index, self.combo)
        header.insertWidget(index + 1, self.refresh_button)
        header.insertWidget(index + 2, self.centre_button)
        header.insertWidget(index + 3, self.cloud_button)

        self.combo.currentIndexChanged.connect(self.save_selection)
        self.refresh_button.clicked.connect(self.refresh)

        self.refresh()

    def open_model_centre(self):
        from app.ui.dialogs.model_centre import ModelCentre
        ModelCentre(self.window, self.window).exec()

    def open_cloud_centre(self):
        from app.ui.dialogs.cloud_ai_centre import CloudAICentre

        if not hasattr(self, "cloud_manager"):
            from app.core.ai.cloud_provider_manager import CloudProviderManager
            self.cloud_manager = CloudProviderManager()

        CloudAICentre(
            self.window,
            self.cloud_manager,
        ).exec()

    def refresh(self):
        self.refresh_button.setEnabled(False)
        self.combo.blockSignals(True)
        self.combo.clear()

        try:
            models = self.manager.get_model_names()

            if not models:
                self.combo.addItem("No models installed", None)
                self.window.status_label.setText(
                    "● Ollama online · No models"
                )
                self.window.settings.remove("preferred_model")
                return

            preferred = self.window.settings.value(
                "preferred_model", ""
            )

            for name in models:
                self.combo.addItem(name, name)

            index = self.combo.findData(preferred)
            self.combo.setCurrentIndex(index if index >= 0 else 0)

            selected = self.combo.currentData()
            if selected:
                self.window.settings.setValue(
                    "preferred_model", selected
                )

            self.window.status_label.setText(
                f"● Ollama online · {len(models)} model(s)"
            )

        except OllamaError as error:
            self.combo.addItem("Ollama unavailable", None)
            self.window.status_label.setText("● Ollama offline")
            self.window.status_label.setToolTip(str(error))

        finally:
            self.combo.blockSignals(False)
            self.refresh_button.setEnabled(True)

    def save_selection(self, index):
        name = self.combo.itemData(index)
        if name:
            self.window.settings.setValue("preferred_model", name)

    def get_selected_model(self):
        return self.combo.currentData() or None

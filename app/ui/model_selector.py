
from PySide6.QtWidgets import QComboBox, QPushButton

from app.core.ai.model_manager import (
    OllamaError,
    OllamaModelManager
)


class ModelSelector:
    """Adds Ollama model selection to the existing Zorvex header."""

    def __init__(self, main_window):
        self.window = main_window
        self.manager = OllamaModelManager(timeout=4)

        self.combo = QComboBox()
        self.combo.setObjectName("modelSelector")
        self.combo.setMinimumWidth(190)
        self.combo.setMaximumWidth(260)
        self.combo.setToolTip("Select the AI model")

        self.refresh_button = QPushButton()
        self.refresh_button.setObjectName("modelRefreshButton")
        self.refresh_button.setText("Refresh")
        self.refresh_button.setToolTip(
            "Refresh the list of installed Ollama models"
        )

        header_layout = self.window.header.layout()
        insert_at = header_layout.indexOf(self.window.clear_button)

        if insert_at < 0:
            insert_at = header_layout.count() - 1

        header_layout.insertWidget(insert_at, self.combo)
        header_layout.insertWidget(insert_at + 1, self.refresh_button)

        self.combo.currentIndexChanged.connect(
            self.save_selection
        )
        self.refresh_button.clicked.connect(self.refresh)

        self.refresh()

    def refresh(self):
        """Reload installed models and restore the preferred selection."""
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
                self.window.status_label.setToolTip(
                    "Ollama is running, but no models are installed."
                )
                self.window.settings.remove("preferred_model")
                return

            preferred = self.window.settings.value(
                "preferred_model", ""
            )

            for model_name in models:
                self.combo.addItem(model_name, model_name)

            if preferred in models:
                selected_index = self.combo.findData(preferred)
            else:
                selected_index = 0

            self.combo.setCurrentIndex(selected_index)

            selected_model = self.combo.currentData()

            if selected_model:
                self.window.settings.setValue(
                    "preferred_model", selected_model
                )

            self.window.status_label.setText(
                f"● Ollama online · {len(models)} model(s)"
            )
            self.window.status_label.setToolTip(
                "Installed models:\n" + "\n".join(models)
            )

        except OllamaError as error:
            self.combo.clear()
            self.combo.addItem("Ollama unavailable", None)

            self.window.status_label.setText(
                "● Ollama offline"
            )
            self.window.status_label.setToolTip(str(error))

        except Exception as error:
            self.combo.clear()
            self.combo.addItem("Model loading failed", None)

            self.window.status_label.setText(
                "● Model loading failed"
            )
            self.window.status_label.setToolTip(str(error))

        finally:
            self.combo.blockSignals(False)
            self.refresh_button.setEnabled(True)

    def save_selection(self, index):
        """Persist the selected model."""
        model_name = self.combo.itemData(index)

        if not model_name:
            return

        self.window.settings.setValue(
            "preferred_model", model_name
        )

        self.window.status_label.setToolTip(
            f"Selected model: {model_name}"
        )

    def get_selected_model(self):
        """Return the currently selected installed model."""
        model_name = self.combo.currentData()

        if not model_name:
            return None

        return model_name

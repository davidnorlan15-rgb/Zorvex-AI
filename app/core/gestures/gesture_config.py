
import json
from pathlib import Path


class GestureConfig:

    DEFAULTS = {
        "sensitivity": 1.0,
        "enabled_gestures": {
            "cursor": True,
            "click": True,
            "scroll": True,
            "app_switch": True
        },
        "start_paused": True,
        "camera_index": 0,
        "emergency_stop": True
    }

    def __init__(self):
        project_root = Path(__file__).resolve().parents[3]

        self.config_dir = project_root / "data" / "gestures"
        self.config_file = self.config_dir / "settings.json"

        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.settings = self.load()

    def copy_defaults(self):
        return json.loads(json.dumps(self.DEFAULTS))

    def validate_sensitivity(self, value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            return 1.0

        return max(0.2, min(2.0, value))

    def load(self):
        if not self.config_file.exists():
            settings = self.copy_defaults()
            self.settings = settings
            self.save()
            return settings

        try:
            with open(self.config_file, "r", encoding="utf-8") as file:
                saved = json.load(file)

            settings = self.copy_defaults()

            if isinstance(saved, dict):
                for key in settings:
                    if key in saved and key != "enabled_gestures":
                        settings[key] = saved[key]

                saved_gestures = saved.get("enabled_gestures", {})

                if isinstance(saved_gestures, dict):
                    for key in settings["enabled_gestures"]:
                        value = saved_gestures.get(key)
                        if isinstance(value, bool):
                            settings["enabled_gestures"][key] = value

            settings["sensitivity"] = self.validate_sensitivity(
                settings["sensitivity"]
            )

            camera = settings["camera_index"]
            if isinstance(camera, bool) or not isinstance(camera, int):
                settings["camera_index"] = 0
            else:
                settings["camera_index"] = max(0, camera)

            settings["start_paused"] = bool(settings["start_paused"])
            settings["emergency_stop"] = bool(settings["emergency_stop"])

            self.settings = settings
            return settings

        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            settings = self.copy_defaults()
            self.settings = settings
            self.save()
            return settings

    def save(self):
        self.config_dir.mkdir(parents=True, exist_ok=True)

        with open(self.config_file, "w", encoding="utf-8") as file:
            json.dump(self.settings, file, indent=4)

    def save_defaults(self):
        self.settings = self.copy_defaults()
        self.save()

    def get(self, key, default=None):
        return self.settings.get(key, default)

    def set(self, key, value):
        if key not in self.DEFAULTS:
            raise KeyError(f"Unknown gesture setting: {key}")

        if key == "sensitivity":
            value = self.validate_sensitivity(value)

        elif key == "camera_index":
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError("Camera index must be an integer.")
            value = max(0, value)

        elif key in ("start_paused", "emergency_stop"):
            value = bool(value)

        elif key == "enabled_gestures":
            if not isinstance(value, dict):
                raise ValueError("Gesture settings must be a dictionary.")

            updated = self.settings["enabled_gestures"].copy()

            for gesture, enabled in value.items():
                if gesture in updated and isinstance(enabled, bool):
                    updated[gesture] = enabled

            value = updated

        self.settings[key] = value
        self.save()

    def gesture_enabled(self, gesture):
        return self.settings["enabled_gestures"].get(gesture, False)

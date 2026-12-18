import json
import sqlite3

from pathlib import Path

from app.core.accounts.account_store import AccountStore


class AvatarStore:
    """
    Persistent avatar customisation storage for Zorvex AI.

    Avatar settings are stored in the existing accounts database.
    Existing account fields and uploaded avatar paths are preserved.
    """

    DEFAULT_CONFIG = {
        "style": "Modern",
        "skin_tone": "Medium",
        "hair_style": "Short",
        "hair_color": "Dark",
        "outfit": "Casual",
        "outfit_color": "Violet",
        "accessory": "None",
        "background": "Midnight",
        "frame": "Classic",
    }

    OPTIONS = {
        "style": {
            "Modern", "Pixel", "Illustrated", "Minimal", "Futuristic"
        },
        "skin_tone": {
            "Light", "Fair", "Medium", "Tan", "Deep", "Dark"
        },
        "hair_style": {
            "Short", "Medium", "Long", "Curly", "Wavy",
            "Buzz Cut", "Bald"
        },
        "hair_color": {
            "Dark", "Black", "Brown", "Blonde", "Auburn",
            "Silver", "Blue", "Violet"
        },
        "outfit": {
            "Casual", "Formal", "Streetwear", "Sport",
            "Techwear", "Classic"
        },
        "outfit_color": {
            "Violet", "Blue", "Red", "Green", "Orange",
            "Pink", "White", "Black", "Silver"
        },
        "accessory": {
            "None", "Glasses", "Headphones", "Cap",
            "Headset", "Crown"
        },
        "background": {
            "Midnight", "Violet", "Ocean", "Sunset",
            "Forest", "Slate", "Light"
        },
        "frame": {
            "Classic", "None", "Violet Glow", "Silver",
            "Gold", "Neon"
        },
    }

    def __init__(self, db_path=None):
        account_store = AccountStore(db_path=db_path)
        self.db_path = Path(account_store.db_path)

        self._initialize()

    def _connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self):
        with self._connect() as db:
            columns = {
                row["name"]
                for row in db.execute(
                    "PRAGMA table_info(accounts)"
                ).fetchall()
            }

            if "avatar_config" not in columns:
                db.execute("""
                    ALTER TABLE accounts
                    ADD COLUMN avatar_config TEXT NOT NULL DEFAULT '{}'
                """)

            db.commit()

    @classmethod
    def validate_config(cls, config):
        if not isinstance(config, dict):
            raise ValueError("Avatar configuration must be a dictionary.")

        clean = dict(cls.DEFAULT_CONFIG)

        for key, value in config.items():
            if key not in cls.OPTIONS:
                raise ValueError(
                    f"Unsupported avatar setting: {key}"
                )

            if not isinstance(value, str):
                raise ValueError(
                    f"Avatar setting '{key}' must be text."
                )

            if value not in cls.OPTIONS[key]:
                raise ValueError(
                    f"Invalid value for avatar setting '{key}'."
                )

            clean[key] = value

        return clean

    def get_config(self, account_id):
        with self._connect() as db:
            row = db.execute("""
                SELECT avatar_config
                FROM accounts
                WHERE id = ?
            """, (account_id,)).fetchone()

        if not row:
            return None

        raw = row["avatar_config"] or "{}"

        try:
            config = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            config = {}

        if not isinstance(config, dict):
            config = {}

        merged = dict(self.DEFAULT_CONFIG)

        for key, value in config.items():
            if key in self.OPTIONS and value in self.OPTIONS[key]:
                merged[key] = value

        return merged

    def save_config(self, account_id, config):
        clean = self.validate_config(config)
        encoded = json.dumps(
            clean,
            separators=(",", ":"),
            ensure_ascii=True
        )

        with self._connect() as db:
            cursor = db.execute("""
                UPDATE accounts
                SET avatar_config = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                encoded,
                AccountStore.timestamp(),
                account_id
            ))

            db.commit()

            if cursor.rowcount == 0:
                raise ValueError("Account not found.")

        return clean

    def reset_config(self, account_id):
        return self.save_config(
            account_id,
            dict(self.DEFAULT_CONFIG)
        )

    def get_public_config(self, account_id, viewer_id=None):
        """
        Return avatar settings only when the profile is visible
        to the requesting viewer.
        """
        store = AccountStore(db_path=self.db_path)
        profile = store.get_public_profile(
            account_id,
            viewer_id=viewer_id
        )

        if not profile:
            return None

        if (
            profile.get("profile_visibility") == "private"
            and viewer_id != account_id
        ):
            # Private profiles do not expose their custom avatar.
            return None

        return self.get_config(account_id)

import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path


class AccountStore:
    """Local account, privacy, avatar and social storage for Zorvex AI."""

    PASSWORD_LENGTH_MIN = 10
    PASSWORD_LENGTH_MAX = 128
    AVATAR_CONFIG_MAX_BYTES = 20_000

    USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,24}$")
    EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    DEFAULT_AVATAR_CONFIG = {
        "style": "default",
        "background": "default",
        "frame": "none",
        "hair": "default",
        "hair_color": "#303030",
        "skin_tone": "default",
        "outfit": "default",
        "outfit_color": "#6655AA",
        "accessories": [],
        "effects": [],
    }

    def __init__(self, db_path=None):
        project_root = Path(__file__).resolve().parents[3]

        data_dir = project_root / "data" / "accounts"
        data_dir.mkdir(parents=True, exist_ok=True)

        self.db_path = Path(
            db_path or data_dir / "zorvex_accounts.db"
        )
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.initialize()

    @staticmethod
    def timestamp():
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    # =========================================================
    # DATABASE
    # =========================================================

    def initialize(self):
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    id TEXT PRIMARY KEY,
                    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    bio TEXT NOT NULL DEFAULT '',
                    avatar_path TEXT NOT NULL DEFAULT '',
                    theme TEXT NOT NULL DEFAULT 'System',
                    language TEXT NOT NULL DEFAULT 'English',
                    response_style TEXT NOT NULL DEFAULT 'Balanced',
                    voice_id TEXT NOT NULL DEFAULT '',
                    is_cloud_linked INTEGER NOT NULL DEFAULT 0,
                    sync_enabled INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_login TEXT
                )
            """)

            columns = {
                row["name"]
                for row in db.execute(
                    "PRAGMA table_info(accounts)"
                ).fetchall()
            }

            migrations = {
                "zorvex_id": "TEXT",
                "profile_visibility": (
                    "TEXT NOT NULL DEFAULT 'private'"
                ),
                "friend_requests_enabled": (
                    "INTEGER NOT NULL DEFAULT 1"
                ),
                "show_online_status": (
                    "INTEGER NOT NULL DEFAULT 0"
                ),
            }

            for column, definition in migrations.items():
                if column not in columns:
                    db.execute(
                        f"ALTER TABLE accounts "
                        f"ADD COLUMN {column} {definition}"
                    )

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_accounts_username
                ON accounts(username)
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_accounts_email
                ON accounts(email)
            """)

            db.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS
                idx_accounts_zorvex_id
                ON accounts(zorvex_id)
                WHERE zorvex_id IS NOT NULL
            """)

            missing_ids = db.execute("""
                SELECT id
                FROM accounts
                WHERE zorvex_id IS NULL OR zorvex_id = ''
            """).fetchall()

            for account in missing_ids:
                db.execute("""
                    UPDATE accounts
                    SET zorvex_id = ?
                    WHERE id = ?
                """, (
                    self.generate_zorvex_id(db),
                    account["id"]
                ))

            # Dedicated persistent avatar configuration.
            db.execute("""
                CREATE TABLE IF NOT EXISTS avatar_configs (
                    account_id TEXT PRIMARY KEY,
                    config_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(account_id)
                        REFERENCES accounts(id) ON DELETE CASCADE
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS friend_requests (
                    id TEXT PRIMARY KEY,
                    sender_id TEXT NOT NULL,
                    receiver_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(sender_id)
                        REFERENCES accounts(id) ON DELETE CASCADE,
                    FOREIGN KEY(receiver_id)
                        REFERENCES accounts(id) ON DELETE CASCADE,
                    CHECK(sender_id != receiver_id)
                )
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_friend_requests_receiver
                ON friend_requests(receiver_id, status)
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_friend_requests_sender
                ON friend_requests(sender_id, status)
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS friendships (
                    id TEXT PRIMARY KEY,
                    user_a TEXT NOT NULL,
                    user_b TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_a)
                        REFERENCES accounts(id) ON DELETE CASCADE,
                    FOREIGN KEY(user_b)
                        REFERENCES accounts(id) ON DELETE CASCADE,
                    UNIQUE(user_a, user_b),
                    CHECK(user_a < user_b)
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS blocked_users (
                    id TEXT PRIMARY KEY,
                    blocker_id TEXT NOT NULL,
                    blocked_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(blocker_id)
                        REFERENCES accounts(id) ON DELETE CASCADE,
                    FOREIGN KEY(blocked_id)
                        REFERENCES accounts(id) ON DELETE CASCADE,
                    UNIQUE(blocker_id, blocked_id),
                    CHECK(blocker_id != blocked_id)
                )
            """)

            db.commit()

    @staticmethod
    def generate_zorvex_id(db):
        while True:
            value = "ZVX-" + secrets.token_hex(4).upper()

            exists = db.execute("""
                SELECT 1 FROM accounts WHERE zorvex_id = ?
            """, (value,)).fetchone()

            if not exists:
                return value

    # =========================================================
    # VALIDATION AND PASSWORDS
    # =========================================================

    @classmethod
    def validate_registration(cls, username, email, password):
        username = username.strip()
        email = email.strip().lower()

        if not cls.USERNAME_PATTERN.fullmatch(username):
            raise ValueError(
                "Username must contain 3–24 characters and use "
                "only letters, numbers and underscores."
            )

        if not cls.EMAIL_PATTERN.fullmatch(email):
            raise ValueError("Please enter a valid email address.")

        if not isinstance(password, str):
            raise ValueError("Password must be text.")

        if len(password) < cls.PASSWORD_LENGTH_MIN:
            raise ValueError(
                "Password must contain at least 10 characters."
            )

        if len(password) > cls.PASSWORD_LENGTH_MAX:
            raise ValueError("Password is too long.")

        return username, email

    @staticmethod
    def hash_password(password, salt=None):
        if salt is None:
            salt = secrets.token_bytes(16)

        password_hash = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=2**14,
            r=8,
            p=1,
            dklen=64
        )

        return password_hash.hex(), salt.hex()

    # =========================================================
    # REGISTRATION AND LOGIN
    # =========================================================

    def create_account(
        self,
        username,
        email,
        password,
        display_name=None
    ):
        username, email = self.validate_registration(
            username, email, password
        )

        display_name = (display_name or username).strip()

        if not display_name:
            raise ValueError("Display name cannot be empty.")

        if len(display_name) > 60:
            raise ValueError(
                "Display name must be 60 characters or fewer."
            )

        password_hash, password_salt = self.hash_password(password)

        account_id = str(uuid.uuid4())
        now = self.timestamp()

        try:
            with self.connect() as db:
                zorvex_id = self.generate_zorvex_id(db)

                db.execute("""
                    INSERT INTO accounts (
                        id, username, email,
                        password_hash, password_salt,
                        display_name, zorvex_id,
                        created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    account_id,
                    username,
                    email,
                    password_hash,
                    password_salt,
                    display_name,
                    zorvex_id,
                    now,
                    now
                ))

                db.commit()

        except sqlite3.IntegrityError:
            raise ValueError(
                "That username or email address is already registered."
            )

        # Create a default avatar configuration for the new account.
        self.save_avatar_config(
            account_id,
            self.DEFAULT_AVATAR_CONFIG
        )

        return self.get_profile(account_id)

    def authenticate(self, identifier, password):
        identifier = identifier.strip()

        if not identifier or not password:
            return None

        with self.connect() as db:
            row = db.execute("""
                SELECT *
                FROM accounts
                WHERE username = ? COLLATE NOCASE
                   OR email = ? COLLATE NOCASE
                LIMIT 1
            """, (identifier, identifier)).fetchone()

            if not row:
                return None

            try:
                salt = bytes.fromhex(row["password_salt"])
                expected = bytes.fromhex(row["password_hash"])
            except (ValueError, TypeError):
                return None

            actual = hashlib.scrypt(
                password.encode("utf-8"),
                salt=salt,
                n=2**14,
                r=8,
                p=1,
                dklen=64
            )

            if not hmac.compare_digest(actual, expected):
                return None

            now = self.timestamp()

            db.execute("""
                UPDATE accounts
                SET last_login = ?, updated_at = ?
                WHERE id = ?
            """, (now, now, row["id"]))

            db.commit()

            return self.get_profile(row["id"])

    # =========================================================
    # ACCOUNT PROFILES
    # =========================================================

    def get_profile(self, account_id):
        with self.connect() as db:
            row = db.execute("""
                SELECT
                    id, username, email, display_name,
                    bio, avatar_path, theme, language,
                    response_style, voice_id,
                    is_cloud_linked, sync_enabled,
                    zorvex_id, profile_visibility,
                    friend_requests_enabled, show_online_status,
                    created_at, updated_at, last_login
                FROM accounts
                WHERE id = ?
            """, (account_id,)).fetchone()

            return dict(row) if row else None

    def get_public_profile(
        self,
        account_id,
        viewer_id=None,
        lookup_identifier=None
    ):
        """
        Return profile information according to visibility settings.

        Private profiles are fully visible to their owner and accepted
        friends. Other viewers must provide the exact username or
        Zorvex ID used to locate the private account.
        """
        with self.connect() as db:
            row = db.execute("""
                SELECT
                    id, username, display_name, bio,
                    avatar_path, zorvex_id, profile_visibility
                FROM accounts
                WHERE id = ?
            """, (account_id,)).fetchone()

            if not row:
                return None

            profile = dict(row)

            if viewer_id == account_id:
                return profile

            if profile["profile_visibility"] == "public":
                return profile

            if viewer_id:
                a, b = sorted((viewer_id, account_id))

                friendship = db.execute("""
                    SELECT 1 FROM friendships
                    WHERE user_a = ? AND user_b = ?
                """, (a, b)).fetchone()

                if friendship:
                    return profile

            if not lookup_identifier:
                return None

            identifier = lookup_identifier.strip()

            exact_match = (
                identifier.casefold() == profile["username"].casefold()
                or identifier.upper() == profile["zorvex_id"].upper()
            )

            if not exact_match:
                return None

            return {
                "id": profile["id"],
                "username": profile["username"],
                "display_name": profile["display_name"],
                "bio": "",
                "avatar_path": "",
                "zorvex_id": profile["zorvex_id"],
                "profile_visibility": "private"
            }

    def list_accounts(self):
        """Local account administration helper; never use for discovery UI."""
        with self.connect() as db:
            rows = db.execute("""
                SELECT
                    id, username, email, display_name,
                    avatar_path, zorvex_id, created_at, last_login
                FROM accounts
                ORDER BY created_at ASC
            """).fetchall()

            return [dict(row) for row in rows]

    def update_profile(self, account_id, **changes):
        allowed = {
            "display_name", "bio", "avatar_path",
            "theme", "language", "response_style", "voice_id"
        }

        if not changes:
            return self.get_profile(account_id)

        invalid = set(changes) - allowed
        if invalid:
            raise ValueError(
                "Unsupported profile fields: " + ", ".join(sorted(invalid))
            )

        for field, value in changes.items():
            if not isinstance(value, str):
                raise ValueError(f"{field} must be text.")

        if "display_name" in changes:
            name = changes["display_name"].strip()

            if not name or len(name) > 60:
                raise ValueError(
                    "Display name must contain 1–60 characters."
                )

            changes["display_name"] = name

        if "bio" in changes and len(changes["bio"]) > 500:
            raise ValueError("Bio must be 500 characters or fewer.")

        assignments = [f"{field} = ?" for field in changes]
        values = list(changes.values())
        assignments.append("updated_at = ?")
        values.extend([self.timestamp(), account_id])

        with self.connect() as db:
            cursor = db.execute(
                f"UPDATE accounts SET {', '.join(assignments)} WHERE id = ?",
                values
            )
            db.commit()

            if cursor.rowcount == 0:
                return None

        return self.get_profile(account_id)

    # =========================================================
    # AVATAR CONFIGURATION
    # =========================================================

    def get_avatar_config(self, account_id):
        """
        Load a saved avatar configuration.

        Accounts created before this feature automatically receive
        the default configuration when first loaded.
        """
        with self.connect() as db:
            account = db.execute("""
                SELECT id FROM accounts WHERE id = ?
            """, (account_id,)).fetchone()

            if not account:
                return None

            row = db.execute("""
                SELECT config_json
                FROM avatar_configs
                WHERE account_id = ?
            """, (account_id,)).fetchone()

            if not row:
                config = dict(self.DEFAULT_AVATAR_CONFIG)
                self.save_avatar_config(account_id, config)
                return config

            try:
                config = json.loads(row["config_json"])
            except (json.JSONDecodeError, TypeError):
                config = dict(self.DEFAULT_AVATAR_CONFIG)

            if not isinstance(config, dict):
                config = dict(self.DEFAULT_AVATAR_CONFIG)

            result = dict(self.DEFAULT_AVATAR_CONFIG)
            result.update(config)

            return result

    def save_avatar_config(self, account_id, config):
        """
        Save the user's avatar creator selections as JSON.

        This stores configuration only. Actual avatar rendering and
        image generation are handled by the UI/avatar system.
        """
        if not isinstance(config, dict):
            raise ValueError("Avatar configuration must be a dictionary.")

        try:
            config_json = json.dumps(
                config,
                ensure_ascii=False,
                separators=(",", ":")
            )
        except (TypeError, ValueError):
            raise ValueError(
                "Avatar configuration contains unsupported values."
            )

        if len(config_json.encode("utf-8")) > self.AVATAR_CONFIG_MAX_BYTES:
            raise ValueError("Avatar configuration is too large.")

        now = self.timestamp()

        with self.connect() as db:
            account = db.execute("""
                SELECT id FROM accounts WHERE id = ?
            """, (account_id,)).fetchone()

            if not account:
                raise ValueError("Account not found.")

            db.execute("""
                INSERT INTO avatar_configs (
                    account_id, config_json, updated_at
                )
                VALUES (?, ?, ?)
                ON CONFLICT(account_id)
                DO UPDATE SET
                    config_json = excluded.config_json,
                    updated_at = excluded.updated_at
            """, (account_id, config_json, now))

            db.commit()

        return self.get_avatar_config(account_id)

    def reset_avatar_config(self, account_id):
        """Restore the default avatar configuration."""
        return self.save_avatar_config(
            account_id,
            dict(self.DEFAULT_AVATAR_CONFIG)
        )

    # =========================================================
    # PRIVACY SETTINGS
    # =========================================================

    def update_privacy_settings(
        self,
        account_id,
        profile_visibility=None,
        friend_requests_enabled=None,
        show_online_status=None
    ):
        changes = {}

        if profile_visibility is not None:
            if profile_visibility not in ("public", "private"):
                raise ValueError("Visibility must be public or private.")
            changes["profile_visibility"] = profile_visibility

        if friend_requests_enabled is not None:
            if not isinstance(friend_requests_enabled, bool):
                raise ValueError("Friend request setting must be boolean.")
            changes["friend_requests_enabled"] = int(
                friend_requests_enabled
            )

        if show_online_status is not None:
            if not isinstance(show_online_status, bool):
                raise ValueError("Online status setting must be boolean.")
            changes["show_online_status"] = int(show_online_status)

        if not changes:
            return self.get_profile(account_id)

        changes["updated_at"] = self.timestamp()
        assignments = [f"{field} = ?" for field in changes]
        values = list(changes.values()) + [account_id]

        with self.connect() as db:
            cursor = db.execute(
                f"UPDATE accounts SET {', '.join(assignments)} WHERE id = ?",
                values
            )
            db.commit()

            if cursor.rowcount == 0:
                return None

        return self.get_profile(account_id)

    # =========================================================
    # PROFILE SEARCH
    # =========================================================

    def search_profiles(self, viewer_id, query, limit=30):
        query = query.strip()

        if not query:
            return []

        if not 1 <= limit <= 50:
            raise ValueError("Search limit must be between 1 and 50.")

        exact_id = query.upper()
        partial = f"%{query}%"

        with self.connect() as db:
            rows = db.execute("""
                SELECT
                    id, username, display_name, bio,
                    avatar_path, zorvex_id, profile_visibility
                FROM accounts
                WHERE id != ?
                  AND (
                    (
                        profile_visibility = 'public'
                        AND (
                            username LIKE ? COLLATE NOCASE
                            OR display_name LIKE ? COLLATE NOCASE
                            OR zorvex_id = ?
                        )
                    )
                    OR (
                        profile_visibility = 'private'
                        AND (
                            username = ? COLLATE NOCASE
                            OR zorvex_id = ?
                        )
                    )
                  )
                ORDER BY display_name COLLATE NOCASE
                LIMIT ?
            """, (
                viewer_id,
                partial,
                partial,
                exact_id,
                query,
                exact_id,
                limit
            )).fetchall()

            results = []

            for row in rows:
                profile = dict(row)

                if profile["profile_visibility"] == "private":
                    profile["bio"] = ""
                    profile["avatar_path"] = ""

                results.append(profile)

            return results

    # =========================================================
    # BLOCK CHECKS
    # =========================================================

    @staticmethod
    def _is_blocked(db, user_a, user_b):
        return db.execute("""
            SELECT 1
            FROM blocked_users
            WHERE
                (blocker_id = ? AND blocked_id = ?)
                OR
                (blocker_id = ? AND blocked_id = ?)
        """, (user_a, user_b, user_b, user_a)).fetchone() is not None

    # =========================================================
    # FRIEND REQUESTS
    # =========================================================

    def send_friend_request(
        self,
        sender_id,
        receiver_id,
        lookup_identifier=None
    ):
        if sender_id == receiver_id:
            raise ValueError("You cannot add yourself as a friend.")

        now = self.timestamp()

        with self.connect() as db:
            sender = db.execute("""
                SELECT id FROM accounts WHERE id = ?
            """, (sender_id,)).fetchone()

            receiver = db.execute("""
                SELECT *
                FROM accounts
                WHERE id = ?
            """, (receiver_id,)).fetchone()

            if not sender or not receiver:
                raise ValueError("Account not found.")

            if self._is_blocked(db, sender_id, receiver_id):
                raise ValueError("A friend request cannot be sent.")

            if not receiver["friend_requests_enabled"]:
                raise ValueError(
                    "This user is not accepting friend requests."
                )

            if receiver["profile_visibility"] == "private":
                if not lookup_identifier:
                    raise ValueError(
                        "To request a private profile, search using "
                        "the exact username or Zorvex ID."
                    )

                identifier = lookup_identifier.strip()

                valid_identifier = (
                    identifier.casefold() == receiver["username"].casefold()
                    or identifier.upper() == receiver["zorvex_id"].upper()
                )

                if not valid_identifier:
                    raise ValueError(
                        "Private profiles require an exact username "
                        "or Zorvex ID lookup."
                    )

            a, b = sorted((sender_id, receiver_id))

            friendship = db.execute("""
                SELECT 1 FROM friendships
                WHERE user_a = ? AND user_b = ?
            """, (a, b)).fetchone()

            if friendship:
                raise ValueError("You are already friends.")

            existing = db.execute("""
                SELECT *
                FROM friend_requests
                WHERE
                    (sender_id = ? AND receiver_id = ?)
                    OR
                    (sender_id = ? AND receiver_id = ?)
                ORDER BY created_at DESC
                LIMIT 1
            """, (
                sender_id, receiver_id,
                receiver_id, sender_id
            )).fetchone()

            if existing and existing["status"] == "pending":
                if existing["sender_id"] == receiver_id:
                    db.execute("""
                        UPDATE friend_requests
                        SET status = 'accepted', updated_at = ?
                        WHERE id = ?
                    """, (now, existing["id"]))

                    db.execute("""
                        INSERT OR IGNORE INTO friendships
                        (id, user_a, user_b, created_at)
                        VALUES (?, ?, ?, ?)
                    """, (str(uuid.uuid4()), a, b, now))

                    db.commit()
                    return "accepted"

                raise ValueError("You already have a pending request.")

            if existing and existing["status"] == "accepted":
                raise ValueError("You are already friends.")

            request_id = str(uuid.uuid4())

            db.execute("""
                INSERT INTO friend_requests (
                    id, sender_id, receiver_id,
                    status, created_at, updated_at
                )
                VALUES (?, ?, ?, 'pending', ?, ?)
            """, (
                request_id, sender_id, receiver_id, now, now
            ))

            db.commit()
            return request_id

    def get_incoming_requests(self, account_id):
        with self.connect() as db:
            rows = db.execute("""
                SELECT
                    r.id AS request_id,
                    r.created_at,
                    a.id AS account_id,
                    a.username,
                    a.display_name,
                    a.avatar_path,
                    a.zorvex_id
                FROM friend_requests r
                JOIN accounts a ON a.id = r.sender_id
                WHERE r.receiver_id = ?
                  AND r.status = 'pending'
                  AND NOT EXISTS (
                      SELECT 1 FROM blocked_users b
                      WHERE
                        (b.blocker_id = ? AND b.blocked_id = a.id)
                        OR
                        (b.blocker_id = a.id AND b.blocked_id = ?)
                  )
                ORDER BY r.created_at DESC
            """, (account_id, account_id, account_id)).fetchall()

            return [dict(row) for row in rows]

    def get_outgoing_requests(self, account_id):
        with self.connect() as db:
            rows = db.execute("""
                SELECT
                    r.id AS request_id,
                    r.created_at,
                    a.id AS account_id,
                    a.username,
                    a.display_name,
                    a.avatar_path,
                    a.zorvex_id
                FROM friend_requests r
                JOIN accounts a ON a.id = r.receiver_id
                WHERE r.sender_id = ?
                  AND r.status = 'pending'
                  AND NOT EXISTS (
                      SELECT 1 FROM blocked_users b
                      WHERE
                        (b.blocker_id = ? AND b.blocked_id = a.id)
                        OR
                        (b.blocker_id = a.id AND b.blocked_id = ?)
                  )
                ORDER BY r.created_at DESC
            """, (account_id, account_id, account_id)).fetchall()

            return [dict(row) for row in rows]

    def respond_to_friend_request(
        self,
        account_id,
        request_id,
        accept=True
    ):
        if not isinstance(accept, bool):
            raise ValueError("accept must be True or False.")

        now = self.timestamp()

        with self.connect() as db:
            request = db.execute("""
                SELECT *
                FROM friend_requests
                WHERE id = ?
                  AND receiver_id = ?
                  AND status = 'pending'
            """, (request_id, account_id)).fetchone()

            if not request:
                raise ValueError(
                    "This friend request is no longer available."
                )

            sender_id = request["sender_id"]

            if accept:
                if self._is_blocked(db, account_id, sender_id):
                    raise ValueError(
                        "This friend request cannot be accepted."
                    )

                a, b = sorted((account_id, sender_id))

                db.execute("""
                    INSERT OR IGNORE INTO friendships
                    (id, user_a, user_b, created_at)
                    VALUES (?, ?, ?, ?)
                """, (str(uuid.uuid4()), a, b, now))

                status = "accepted"
            else:
                status = "declined"

            db.execute("""
                UPDATE friend_requests
                SET status = ?, updated_at = ?
                WHERE id = ?
            """, (status, now, request_id))

            db.commit()
            return status

    def cancel_friend_request(self, account_id, request_id):
        with self.connect() as db:
            cursor = db.execute("""
                UPDATE friend_requests
                SET status = 'cancelled', updated_at = ?
                WHERE id = ?
                  AND sender_id = ?
                  AND status = 'pending'
            """, (self.timestamp(), request_id, account_id))

            db.commit()

            if cursor.rowcount == 0:
                raise ValueError("Pending friend request not found.")

            return True

    # =========================================================
    # FRIEND LIST
    # =========================================================

    def get_friends(self, account_id):
        with self.connect() as db:
            rows = db.execute("""
                SELECT
                    a.id,
                    a.username,
                    a.display_name,
                    a.avatar_path,
                    a.zorvex_id,
                    f.created_at AS friends_since
                FROM friendships f
                JOIN accounts a
                    ON a.id = CASE
                        WHEN f.user_a = ? THEN f.user_b
                        ELSE f.user_a
                    END
                WHERE (f.user_a = ? OR f.user_b = ?)
                  AND NOT EXISTS (
                      SELECT 1
                      FROM blocked_users b
                      WHERE
                        (b.blocker_id = ? AND b.blocked_id = a.id)
                        OR
                        (b.blocker_id = a.id AND b.blocked_id = ?)
                  )
                ORDER BY a.display_name COLLATE NOCASE
            """, (
                account_id,
                account_id,
                account_id,
                account_id,
                account_id
            )).fetchall()

            return [dict(row) for row in rows]

    def remove_friend(self, account_id, friend_id):
        if account_id == friend_id:
            raise ValueError("Invalid friend account.")

        a, b = sorted((account_id, friend_id))

        with self.connect() as db:
            cursor = db.execute("""
                DELETE FROM friendships
                WHERE user_a = ? AND user_b = ?
            """, (a, b))

            db.commit()
            return cursor.rowcount > 0

    # =========================================================
    # BLOCKING
    # =========================================================

    def block_user(self, blocker_id, blocked_id):
        if blocker_id == blocked_id:
            raise ValueError("You cannot block yourself.")

        now = self.timestamp()

        with self.connect() as db:
            blocker = db.execute("""
                SELECT 1 FROM accounts WHERE id = ?
            """, (blocker_id,)).fetchone()

            blocked = db.execute("""
                SELECT 1 FROM accounts WHERE id = ?
            """, (blocked_id,)).fetchone()

            if not blocker or not blocked:
                raise ValueError("Account not found.")

            db.execute("""
                INSERT OR IGNORE INTO blocked_users
                (id, blocker_id, blocked_id, created_at)
                VALUES (?, ?, ?, ?)
            """, (str(uuid.uuid4()), blocker_id, blocked_id, now))

            a, b = sorted((blocker_id, blocked_id))

            db.execute("""
                DELETE FROM friendships
                WHERE user_a = ? AND user_b = ?
            """, (a, b))

            db.execute("""
                UPDATE friend_requests
                SET status = 'cancelled', updated_at = ?
                WHERE status = 'pending'
                  AND (
                    (sender_id = ? AND receiver_id = ?)
                    OR
                    (sender_id = ? AND receiver_id = ?)
                  )
            """, (
                now,
                blocker_id, blocked_id,
                blocked_id, blocker_id
            ))

            db.commit()
            return True

    def unblock_user(self, blocker_id, blocked_id):
        with self.connect() as db:
            cursor = db.execute("""
                DELETE FROM blocked_users
                WHERE blocker_id = ? AND blocked_id = ?
            """, (blocker_id, blocked_id))

            db.commit()
            return cursor.rowcount > 0

    def get_blocked_users(self, account_id):
        with self.connect() as db:
            rows = db.execute("""
                SELECT
                    a.id,
                    a.username,
                    a.display_name,
                    a.zorvex_id,
                    b.created_at AS blocked_at
                FROM blocked_users b
                JOIN accounts a ON a.id = b.blocked_id
                WHERE b.blocker_id = ?
                ORDER BY b.created_at DESC
            """, (account_id,)).fetchall()

            return [dict(row) for row in rows]

    # =========================================================
    # CLOUD SYNC PREFERENCE
    # =========================================================

    def set_sync_enabled(self, account_id, enabled):
        """
        Saves the user's explicit sync preference.
        Actual cloud synchronisation is not implemented yet.
        """
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be True or False.")

        with self.connect() as db:
            cursor = db.execute("""
                UPDATE accounts
                SET sync_enabled = ?, updated_at = ?
                WHERE id = ?
            """, (
                int(enabled),
                self.timestamp(),
                account_id
            ))

            db.commit()
            return cursor.rowcount > 0

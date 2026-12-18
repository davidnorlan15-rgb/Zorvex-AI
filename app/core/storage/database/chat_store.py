
import sqlite3
from pathlib import Path
from datetime import datetime


class ChatStore:
    def __init__(self):
        project_root = Path(__file__).resolve().parents[4]
        data_dir = project_root / "data" / "conversations"
        data_dir.mkdir(parents=True, exist_ok=True)

        self.db_path = data_dir / "zorvex_chats.db"
        self.initialize()

    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self):
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL DEFAULT 'New conversation',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
                )
            """)
            db.commit()

    def create_conversation(self, title="New conversation"):
        now = datetime.now().isoformat(timespec="seconds")

        with self.connect() as db:
            cursor = db.execute("""
                INSERT INTO conversations (title, created_at, updated_at)
                VALUES (?, ?, ?)
            """, (title, now, now))
            db.commit()
            return cursor.lastrowid

    def get_conversations(self, search=""):
        with self.connect() as db:
            if search:
                cursor = db.execute("""
                    SELECT * FROM conversations
                    WHERE title LIKE ?
                    ORDER BY updated_at DESC
                """, (f"%{search}%",))
            else:
                cursor = db.execute("""
                    SELECT * FROM conversations
                    ORDER BY updated_at DESC
                """)

            return [dict(row) for row in cursor.fetchall()]

    def get_conversation(self, conversation_id):
        with self.connect() as db:
            cursor = db.execute("""
                SELECT * FROM conversations WHERE id = ?
            """, (conversation_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_conversation_title(self, conversation_id, title):
        now = datetime.now().isoformat(timespec="seconds")

        with self.connect() as db:
            db.execute("""
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ?
            """, (title, now, conversation_id))
            db.commit()

    def add_message(self, conversation_id, role, content):
        now = datetime.now().isoformat(timespec="seconds")

        with self.connect() as db:
            db.execute("""
                INSERT INTO messages
                (conversation_id, role, content, created_at)
                VALUES (?, ?, ?, ?)
            """, (conversation_id, role, content, now))

            db.execute("""
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
            """, (now, conversation_id))
            db.commit()

    def get_messages(self, conversation_id):
        with self.connect() as db:
            cursor = db.execute("""
                SELECT * FROM messages
                WHERE conversation_id = ?
                ORDER BY id ASC
            """, (conversation_id,))
            return [dict(row) for row in cursor.fetchall()]

    def update_message(self, message_id, content):
        with self.connect() as db:
            cursor = db.execute("""
                UPDATE messages
                SET content = ?
                WHERE id = ?
            """, (content, message_id))

            row = db.execute("""
                SELECT conversation_id
                FROM messages WHERE id = ?
            """, (message_id,)).fetchone()

            if row:
                now = datetime.now().isoformat(timespec="seconds")
                db.execute("""
                    UPDATE conversations
                    SET updated_at = ?
                    WHERE id = ?
                """, (now, row["conversation_id"]))

            db.commit()
            return cursor.rowcount > 0

    def delete_message(self, message_id):
        with self.connect() as db:
            row = db.execute("""
                SELECT conversation_id
                FROM messages WHERE id = ?
            """, (message_id,)).fetchone()

            db.execute("""
                DELETE FROM messages WHERE id = ?
            """, (message_id,))

            if row:
                now = datetime.now().isoformat(timespec="seconds")
                db.execute("""
                    UPDATE conversations
                    SET updated_at = ?
                    WHERE id = ?
                """, (now, row["conversation_id"]))

            db.commit()

    def delete_messages_after(self, conversation_id, message_id):
        with self.connect() as db:
            db.execute("""
                DELETE FROM messages
                WHERE conversation_id = ? AND id > ?
            """, (conversation_id, message_id))

            now = datetime.now().isoformat(timespec="seconds")
            db.execute("""
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
            """, (now, conversation_id))
            db.commit()

    def clear_conversation(self, conversation_id):
        with self.connect() as db:
            db.execute("""
                DELETE FROM messages
                WHERE conversation_id = ?
            """, (conversation_id,))

            now = datetime.now().isoformat(timespec="seconds")
            db.execute("""
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
            """, (now, conversation_id))
            db.commit()

    def delete_conversation(self, conversation_id):
        with self.connect() as db:
            db.execute("""
                DELETE FROM conversations
                WHERE id = ?
            """, (conversation_id,))
            db.commit()

    def clear_all(self):
        with self.connect() as db:
            db.execute("DELETE FROM messages")
            db.execute("DELETE FROM conversations")
            db.commit()

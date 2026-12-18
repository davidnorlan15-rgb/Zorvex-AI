from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QTabWidget, QWidget, QMessageBox, QComboBox, QCheckBox,
    QDialogButtonBox, QFrame, QInputDialog
)

from app.core.accounts.account_store import AccountStore


class SocialHubDialog(QDialog):
    """Local-device Social Hub prototype for Zorvex AI."""

    def __init__(self, account_id, parent=None):
        super().__init__(parent)

        self.account_id = account_id
        self.store = AccountStore()
        self.setWindowTitle("Zorvex Social Hub")
        self.setMinimumSize(760, 620)
        self.resize(900, 700)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Social Hub")
        title.setObjectName("hubTitle")
        subtitle = QLabel(
            "Manage connections and profile privacy on this device."
        )
        subtitle.setObjectName("hubSubtitle")
        subtitle.setWordWrap(True)
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col)
        header.addStretch()

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_all)
        header.addWidget(self.refresh_button)
        root.addLayout(header)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)

        self.build_discover_tab()
        self.build_requests_tab()
        self.build_friends_tab()
        self.build_blocked_tab()
        self.build_privacy_tab()

        close_row = QHBoxLayout()
        close_row.addStretch()
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        close_row.addWidget(close_button)
        root.addLayout(close_row)

        self.apply_style()
        self.refresh_all()

    # ---------------------------------------------------------
    # TAB BUILDERS
    # ---------------------------------------------------------

    def build_discover_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        intro = QLabel(
            "Search by username or Zorvex ID. Private profiles only "
            "appear when you enter their exact username or ID."
        )
        intro.setWordWrap(True)
        intro.setObjectName("hubHint")
        layout.addWidget(intro)

        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Username or ZVX-XXXXXXXX"
        )
        self.search_input.returnPressed.connect(self.search_profiles)
        search_row.addWidget(self.search_input, 1)

        search_button = QPushButton("Search")
        search_button.clicked.connect(self.search_profiles)
        search_row.addWidget(search_button)
        layout.addLayout(search_row)

        self.search_results = QListWidget()
        self.search_results.setSpacing(5)
        layout.addWidget(self.search_results, 1)

        self.tabs.addTab(page, "Discover")

    def build_requests_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        incoming_title = QLabel("Incoming requests")
        incoming_title.setObjectName("hubSection")
        layout.addWidget(incoming_title)

        self.incoming_list = QListWidget()
        self.incoming_list.setSpacing(4)
        layout.addWidget(self.incoming_list, 1)

        outgoing_title = QLabel("Sent requests")
        outgoing_title.setObjectName("hubSection")
        layout.addWidget(outgoing_title)

        self.outgoing_list = QListWidget()
        self.outgoing_list.setSpacing(4)
        layout.addWidget(self.outgoing_list, 1)

        self.tabs.addTab(page, "Requests")

    def build_friends_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        hint = QLabel(
            "People who have accepted your friend request appear here."
        )
        hint.setObjectName("hubHint")
        layout.addWidget(hint)

        self.friends_list = QListWidget()
        self.friends_list.setSpacing(5)
        layout.addWidget(self.friends_list, 1)

        self.tabs.addTab(page, "Friends")

    def build_blocked_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        hint = QLabel(
            "Blocked accounts cannot send you friend requests or "
            "interact with your account through this local prototype."
        )
        hint.setWordWrap(True)
        hint.setObjectName("hubHint")
        layout.addWidget(hint)

        self.blocked_list = QListWidget()
        self.blocked_list.setSpacing(5)
        layout.addWidget(self.blocked_list, 1)

        self.tabs.addTab(page, "Blocked")

    def build_privacy_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(14)

        heading = QLabel("Profile privacy")
        heading.setObjectName("hubSection")
        layout.addWidget(heading)

        description = QLabel(
            "Choose how other local profiles can discover you. "
            "Private is the default."
        )
        description.setWordWrap(True)
        description.setObjectName("hubHint")
        layout.addWidget(description)

        form = QFormLayout()
        form.setSpacing(12)

        self.visibility_combo = QComboBox()
        self.visibility_combo.addItem("Private", "private")
        self.visibility_combo.addItem("Public", "public")
        form.addRow("Profile visibility", self.visibility_combo)

        layout.addLayout(form)

        self.requests_enabled = QCheckBox(
            "Allow incoming friend requests"
        )
        self.online_status = QCheckBox(
            "Show online status (reserved for a future online version)"
        )
        self.online_status.setEnabled(False)
        self.online_status.setToolTip(
            "Online presence is not implemented in the local-only version."
        )

        layout.addWidget(self.requests_enabled)
        layout.addWidget(self.online_status)

        privacy_note = QLabel(
            "Your email address and password are never shown in profile "
            "discovery. Birthday details and online presence are not "
            "published by this prototype."
        )
        privacy_note.setWordWrap(True)
        privacy_note.setObjectName("hubHint")
        layout.addWidget(privacy_note)

        save_button = QPushButton("Save privacy settings")
        save_button.clicked.connect(self.save_privacy)
        layout.addWidget(save_button)
        layout.addStretch()

        self.tabs.addTab(page, "Privacy")

    # ---------------------------------------------------------
    # REFRESH
    # ---------------------------------------------------------

    def refresh_all(self):
        self.refresh_requests()
        self.refresh_friends()
        self.refresh_blocked()
        self.load_privacy()

    def refresh_requests(self):
        self.incoming_list.clear()
        self.outgoing_list.clear()

        try:
            incoming = self.store.get_incoming_requests(self.account_id)
            outgoing = self.store.get_outgoing_requests(self.account_id)
        except Exception as error:
            self.show_error("Could not load requests", error)
            return

        if not incoming:
            self.add_placeholder(self.incoming_list, "No incoming requests.")

        for request in incoming:
            item = QListWidgetItem()
            self.incoming_list.addItem(item)
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(8, 5, 8, 5)

            info = QLabel(
                f"<b>{self.safe(request.get('display_name'))}</b> "
                f"@{self.safe(request.get('username'))}<br>"
                f"<span style='color:#9699a8'>{self.safe(request.get('zorvex_id'))}</span>"
            )
            info.setTextFormat(Qt.RichText)
            row_layout.addWidget(info, 1)

            accept = QPushButton("Accept")
            accept.clicked.connect(
                lambda checked=False, rid=request["request_id"]:
                self.respond_request(rid, True)
            )
            row_layout.addWidget(accept)

            decline = QPushButton("Decline")
            decline.setObjectName("secondaryButton")
            decline.clicked.connect(
                lambda checked=False, rid=request["request_id"]:
                self.respond_request(rid, False)
            )
            row_layout.addWidget(decline)

            item.setSizeHint(row.sizeHint())
            self.incoming_list.setItemWidget(item, row)

        if not outgoing:
            self.add_placeholder(self.outgoing_list, "No sent requests.")

        for request in outgoing:
            item = QListWidgetItem()
            self.outgoing_list.addItem(item)
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(8, 5, 8, 5)

            info = QLabel(
                f"<b>{self.safe(request.get('display_name'))}</b> "
                f"@{self.safe(request.get('username'))}<br>"
                f"<span style='color:#9699a8'>Pending</span>"
            )
            info.setTextFormat(Qt.RichText)
            row_layout.addWidget(info, 1)

            cancel = QPushButton("Cancel")
            cancel.setObjectName("secondaryButton")
            cancel.clicked.connect(
                lambda checked=False, rid=request["request_id"]:
                self.cancel_request(rid)
            )
            row_layout.addWidget(cancel)

            item.setSizeHint(row.sizeHint())
            self.outgoing_list.setItemWidget(item, row)

    def refresh_friends(self):
        self.friends_list.clear()

        try:
            friends = self.store.get_friends(self.account_id)
        except Exception as error:
            self.show_error("Could not load friends", error)
            return

        if not friends:
            self.add_placeholder(self.friends_list, "You have no friends yet.")

        for friend in friends:
            item = QListWidgetItem()
            self.friends_list.addItem(item)
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(8, 5, 8, 5)

            info = QLabel(
                f"<b>{self.safe(friend.get('display_name'))}</b> "
                f"@{self.safe(friend.get('username'))}<br>"
                f"<span style='color:#9699a8'>{self.safe(friend.get('zorvex_id'))}</span>"
            )
            info.setTextFormat(Qt.RichText)
            row_layout.addWidget(info, 1)

            remove = QPushButton("Remove")
            remove.setObjectName("secondaryButton")
            remove.clicked.connect(
                lambda checked=False, fid=friend["id"]:
                self.remove_friend(fid)
            )
            row_layout.addWidget(remove)

            block = QPushButton("Block")
            block.setObjectName("dangerButton")
            block.clicked.connect(
                lambda checked=False, fid=friend["id"]:
                self.block_user(fid)
            )
            row_layout.addWidget(block)

            item.setSizeHint(row.sizeHint())
            self.friends_list.setItemWidget(item, row)

    def refresh_blocked(self):
        self.blocked_list.clear()

        try:
            blocked = self.store.get_blocked_users(self.account_id)
        except Exception as error:
            self.show_error("Could not load blocked accounts", error)
            return

        if not blocked:
            self.add_placeholder(self.blocked_list, "No blocked accounts.")

        for profile in blocked:
            item = QListWidgetItem()
            self.blocked_list.addItem(item)
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(8, 5, 8, 5)

            info = QLabel(
                f"<b>{self.safe(profile.get('display_name'))}</b> "
                f"@{self.safe(profile.get('username'))}<br>"
                f"<span style='color:#9699a8'>{self.safe(profile.get('zorvex_id'))}</span>"
            )
            info.setTextFormat(Qt.RichText)
            row_layout.addWidget(info, 1)

            unblock = QPushButton("Unblock")
            unblock.setObjectName("secondaryButton")
            unblock.clicked.connect(
                lambda checked=False, uid=profile["id"]:
                self.unblock_user(uid)
            )
            row_layout.addWidget(unblock)

            item.setSizeHint(row.sizeHint())
            self.blocked_list.setItemWidget(item, row)

    def load_privacy(self):
        profile = self.store.get_profile(self.account_id)
        if not profile:
            return

        index = self.visibility_combo.findData(
            profile.get("profile_visibility", "private")
        )
        self.visibility_combo.setCurrentIndex(max(0, index))
        self.requests_enabled.setChecked(
            bool(profile.get("friend_requests_enabled", 1))
        )

    # ---------------------------------------------------------
    # DISCOVERY AND PROFILE VIEW
    # ---------------------------------------------------------

    def search_profiles(self):
        query = self.search_input.text().strip()
        self.search_results.clear()

        if not query:
            self.add_placeholder(
                self.search_results,
                "Enter a username or Zorvex ID to search."
            )
            return

        try:
            results = self.store.search_profiles(
                self.account_id, query, limit=30
            )
        except Exception as error:
            self.show_error("Search failed", error)
            return

        if not results:
            self.add_placeholder(
                self.search_results,
                "No matching profiles were found."
            )
            return

        for profile in results:
            item = QListWidgetItem()
            self.search_results.addItem(item)
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(8, 6, 8, 6)

            visibility = (
                "Private profile" if profile.get("profile_visibility") == "private"
                else "Public profile"
            )
            info = QLabel(
                f"<b>{self.safe(profile.get('display_name'))}</b> "
                f"@{self.safe(profile.get('username'))}<br>"
                f"<span style='color:#9699a8'>"
                f"{self.safe(profile.get('zorvex_id'))} · {visibility}"
                f"</span>"
            )
            info.setTextFormat(Qt.RichText)
            row_layout.addWidget(info, 1)

            view = QPushButton("View")
            view.clicked.connect(
                lambda checked=False, p=profile:
                self.view_profile(p)
            )
            row_layout.addWidget(view)

            add = QPushButton("Add friend")
            add.clicked.connect(
                lambda checked=False, pid=profile["id"], q=query:
                self.send_request(pid, q)
            )
            row_layout.addWidget(add)

            item.setSizeHint(row.sizeHint())
            self.search_results.setItemWidget(item, row)

    def view_profile(self, profile):
        # Search results already contain only fields permitted by the
        # store's public/private discovery rules.
        visibility = profile.get("profile_visibility", "private")
        details = [
            f"Display name: {profile.get('display_name') or '—'}",
            f"Username: @{profile.get('username') or '—'}",
            f"Zorvex ID: {profile.get('zorvex_id') or '—'}",
            f"Visibility: {visibility.title()}",
        ]

        bio = profile.get("bio", "")
        if bio:
            details.append(f"\nAbout:\n{bio}")

        QMessageBox.information(
            self,
            "Zorvex profile",
            "\n".join(details)
        )

    # ---------------------------------------------------------
    # SOCIAL ACTIONS
    # ---------------------------------------------------------

    def send_request(self, receiver_id, lookup_identifier):
        try:
            result = self.store.send_friend_request(
                self.account_id,
                receiver_id,
                lookup_identifier=lookup_identifier
            )
            if result == "accepted":
                QMessageBox.information(
                    self, "Friends", "You are now friends."
                )
            else:
                QMessageBox.information(
                    self, "Request sent", "Your friend request was sent."
                )
            self.refresh_all()
        except Exception as error:
            self.show_error("Could not send friend request", error)

    def respond_request(self, request_id, accept):
        try:
            self.store.respond_to_friend_request(
                self.account_id, request_id, accept=accept
            )
            self.refresh_all()
        except Exception as error:
            self.show_error("Could not update friend request", error)

    def cancel_request(self, request_id):
        try:
            self.store.cancel_friend_request(
                self.account_id, request_id
            )
            self.refresh_all()
        except Exception as error:
            self.show_error("Could not cancel request", error)

    def remove_friend(self, friend_id):
        answer = QMessageBox.question(
            self,
            "Remove friend",
            "Remove this person from your friends list?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return

        try:
            self.store.remove_friend(self.account_id, friend_id)
            self.refresh_all()
        except Exception as error:
            self.show_error("Could not remove friend", error)

    def block_user(self, user_id):
        answer = QMessageBox.question(
            self,
            "Block account",
            "Block this account and remove the friendship if one exists?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return

        try:
            self.store.block_user(self.account_id, user_id)
            self.refresh_all()
        except Exception as error:
            self.show_error("Could not block account", error)

    def unblock_user(self, user_id):
        try:
            self.store.unblock_user(self.account_id, user_id)
            self.refresh_all()
        except Exception as error:
            self.show_error("Could not unblock account", error)

    def save_privacy(self):
        try:
            self.store.update_privacy_settings(
                self.account_id,
                profile_visibility=self.visibility_combo.currentData(),
                friend_requests_enabled=self.requests_enabled.isChecked()
            )
            QMessageBox.information(
                self, "Privacy saved", "Your privacy settings were saved."
            )
            self.refresh_all()
        except Exception as error:
            self.show_error("Could not save privacy settings", error)

    # ---------------------------------------------------------
    # HELPERS AND STYLE
    # ---------------------------------------------------------

    @staticmethod
    def safe(value):
        # Escape text before placing profile values in rich-text labels.
        text = str(value or "")
        return (
            text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&#39;")
        )

    @staticmethod
    def add_placeholder(widget, text):
        item = QListWidgetItem(text)
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        widget.addItem(item)

    def show_error(self, title, error):
        QMessageBox.warning(self, title, str(error))

    def apply_style(self):
        self.setStyleSheet("""
            QDialog {
                background: #191a21;
                color: #f0f0f5;
            }
            QWidget {
                color: #f0f0f5;
                font-size: 10pt;
            }
            QLabel#hubTitle {
                color: #ffffff;
                font-size: 21pt;
                font-weight: 700;
            }
            QLabel#hubSubtitle, QLabel#hubHint {
                color: #a3a5b3;
            }
            QLabel#hubSection {
                color: #c8baff;
                font-size: 12pt;
                font-weight: 700;
            }
            QTabWidget::pane {
                border: 1px solid #373844;
                border-radius: 8px;
                top: -1px;
            }
            QTabBar::tab {
                background: #22232c;
                color: #c7c8d2;
                padding: 10px 16px;
                margin-right: 4px;
                border-top-left-radius: 7px;
                border-top-right-radius: 7px;
            }
            QTabBar::tab:selected {
                background: #8058e8;
                color: white;
            }
            QLineEdit, QComboBox, QListWidget {
                background: #22232c;
                color: #f0f0f5;
                border: 1px solid #373844;
                border-radius: 7px;
                padding: 8px;
            }
            QListWidget::item {
                border: 1px solid #343541;
                border-radius: 7px;
                padding: 3px;
                margin: 2px;
            }
            QPushButton {
                background: #8058e8;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 9px 13px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: #916cf0;
            }
            QPushButton:pressed {
                background: #6843c5;
            }
            QPushButton#secondaryButton {
                background: #30313c;
                color: #e1e1e9;
            }
            QPushButton#secondaryButton:hover {
                background: #3b3c49;
            }
            QPushButton#dangerButton {
                background: #8f3540;
            }
            QPushButton#dangerButton:hover {
                background: #a94350;
            }
            QCheckBox {
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 17px;
                height: 17px;
            }
        """)

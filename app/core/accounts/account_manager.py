from PySide6.QtWidgets import (
    QMessageBox,
    QPushButton,
)

from app.ui.dialogs.account_dialog import AccountDialog
from app.ui.dialogs.social_hub import SocialHubDialog
from app.ui.pages.profile_page import ProfilePage


class AccountManager:
    """Manages Zorvex account sessions and profile navigation."""

    def __init__(self, main_window):
        self.main_window = main_window
        self.current_account = None
        self.profile_page = None
        self.profile_button = None

    @property
    def is_signed_in(self):
        return self.current_account is not None

    @property
    def account_id(self):
        if not self.current_account:
            return None

        return self.current_account.get("id")

    def open_account(self):
        dialog = AccountDialog(self.main_window)
        dialog.exec()

        if getattr(dialog, "signed_out", False):
            self.current_account = None

        elif dialog.current_account:
            self.current_account = dialog.current_account

        self.update_sidebar()

    def sign_out(self):
        """Sign out from the active Zorvex account."""
        self.current_account = None
        self.show_chat()
        self.update_sidebar()

    def open_social_hub(self):
        if not self.is_signed_in:
            answer = QMessageBox.question(
                self.main_window,
                "Sign in required",
                "You need to sign in to use Zorvex Social Hub.\n\n"
                "Would you like to open your account?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )

            if answer == QMessageBox.Yes:
                self.open_account()

            return

        dialog = SocialHubDialog(
            self.account_id,
            self.main_window
        )
        dialog.exec()

    def create_profile_button(self):
        """Add the permanent Profile navigation button."""
        if self.profile_button is not None:
            return

        sidebar = getattr(self.main_window, "sidebar", None)

        if sidebar is None:
            return

        sidebar_layout = sidebar.layout()

        if sidebar_layout is None:
            return

        self.profile_button = QPushButton("My Profile")
        self.profile_button.setObjectName("navButton")
        self.profile_button.setCursor(
            self.profile_button.cursor()
        )
        self.profile_button.setMinimumHeight(40)
        self.profile_button.clicked.connect(self.open_profile)

        account_button = getattr(
            self.main_window,
            "account_button",
            None
        )

        if account_button is not None:
            index = sidebar_layout.indexOf(account_button)

            if index >= 0:
                sidebar_layout.insertWidget(
                    index,
                    self.profile_button
                )
            else:
                sidebar_layout.addWidget(self.profile_button)
        else:
            sidebar_layout.addWidget(self.profile_button)

    def open_profile(self):
        if not self.is_signed_in:
            answer = QMessageBox.question(
                self.main_window,
                "Sign in required",
                "You need a Zorvex account to manage your profile.\n\n"
                "Would you like to open your account?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )

            if answer != QMessageBox.Yes:
                return

            self.open_account()

            if not self.is_signed_in:
                return

        self.create_profile_page()

        if self.profile_page is None:
            QMessageBox.warning(
                self.main_window,
                "Profile unavailable",
                "The Profile page could not be opened."
            )
            return

        self.profile_page.account = dict(self.current_account)
        self.profile_page.account_id = self.account_id
        self.profile_page.load_profile()

        chat_area = getattr(
            self.main_window,
            "chat_area",
            None
        )

        if chat_area is not None:
            chat_area.hide()

        self.profile_page.show()
        self.profile_page.raise_()

    def create_profile_page(self):
        """Create the Profile page inside the main application window."""
        if self.profile_page is not None:
            return

        central = self.main_window.centralWidget()

        if central is None:
            return

        main_layout = central.layout()

        if main_layout is None:
            return

        self.profile_page = ProfilePage(
            account=self.current_account,
            on_back=self.show_chat,
            parent=central
        )

        main_layout.addWidget(self.profile_page, 1)
        self.profile_page.hide()

    def show_chat(self):
        """Return to the normal chat interface."""
        if self.profile_page is not None:
            self.profile_page.hide()

        chat_area = getattr(
            self.main_window,
            "chat_area",
            None
        )

        if chat_area is not None:
            chat_area.show()
            chat_area.raise_()

    def update_sidebar(self):
        if not hasattr(self.main_window, "account_button"):
            return

        self.create_profile_button()

        if self.current_account:
            display_name = (
                self.current_account.get("display_name")
                or self.current_account.get("username")
                or "My Account"
            )

            self.main_window.account_button.setText(
                display_name
            )

            if hasattr(self.main_window, "social_button"):
                self.main_window.social_button.setEnabled(True)

            if self.profile_button is not None:
                self.profile_button.setEnabled(True)

        else:
            self.main_window.account_button.setText("My Account")

            if hasattr(self.main_window, "social_button"):
                self.main_window.social_button.setEnabled(False)

            if self.profile_button is not None:
                self.profile_button.setEnabled(True)

            self.show_chat()
def __init__(self):
    super().__init__()

    self.setWindowTitle("Zorvex AI")
    self.setMinimumSize(1050, 680)
    self.resize(1400, 900)

    self.store = ChatStore()
    self.settings = QSettings("NoltrixGroup", "ZorvexAI")

    self.account_manager = AccountManager(self)

    self.current_chat_id = None
    self.worker = None
    self.workspace = None

    self.current_response = ""
    self.response_card = None
    self.busy = False

    self.typing_timer = None
    self.typing_frame = 0
    self.welcome_widget = None

    self.voice_controller = None
    self.is_listening = False

    self.build_ui()
    self.account_manager.update_sidebar()
    apply_icons_to_widget(self)

    self.setup_voice()
    self.setup_shortcuts()
    self.refresh_history()
    self.show_welcome()
    self.apply_saved_settings()
    self.check_ollama()

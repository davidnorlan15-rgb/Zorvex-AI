from pathlib import Path
import shutil
import sys

target = Path("app/ui/main_window.py")
if not target.is_file():
    print(f"ERROR: Cannot find {target.resolve()}")
    sys.exit(1)

text = target.read_text(encoding="utf-8")
updated = text

def replace_once(old, new, label):
    global updated
    count = updated.count(old)
    if count != 1:
        print(f"ERROR: {label}: expected one match, found {count}. No changes made.")
        sys.exit(2)
    updated = updated.replace(old, new, 1)
    print(f"Prepared: {label}")

replace_once(
'''        saved_voice = self.settings.value("voice_id", "")

        if saved_voice:
''',
'''        saved_voice = self.settings.value(
            "voice_id", self.controller.voice_id
        )

        if saved_voice:
''',
"select detected British default when no saved voice exists"
)

replace_once(
'''        context = self.build_ai_context(self.current_chat_id)
        self.current_response = ""

        self.response_card = self.add_message_widget(
''',
'''        context = self.build_ai_context(self.current_chat_id)
        self.current_response = ""

        auto_speak = self.settings.value(
            "voice_auto_speak", True, type=bool
        )
        if auto_speak and self.voice_controller:
            self.voice_controller.begin_streaming()

        self.response_card = self.add_message_widget(
''',
"begin streaming speech for each response"
)

replace_once(
'''        self.stop_typing_indicator()
        self.current_response += chunk

        self.response_card.update_content(self.current_response)
''',
'''        self.stop_typing_indicator()
        self.current_response += chunk

        auto_speak = self.settings.value(
            "voice_auto_speak", True, type=bool
        )
        if auto_speak and self.voice_controller:
            self.voice_controller.feed_streaming_text(chunk)

        self.response_card.update_content(self.current_response)
''',
"send incoming text chunks to speech buffer"
)

replace_once(
'''        self.finish_generation()
        self.check_ollama()
        self.refresh_history()
        self.scroll_to_bottom()

        self.speak_response(final_response)
''',
'''        if self.voice_controller:
            self.voice_controller.finish_streaming()

        self.finish_generation()
        self.check_ollama()
        self.refresh_history()
        self.scroll_to_bottom()
''',
"flush final sentence and prevent duplicate full-response playback"
)

replace_once(
'''    def handle_stopped(self, partial_response):
        partial_response = partial_response.strip()
''',
'''    def handle_stopped(self, partial_response):
        if self.voice_controller:
            self.voice_controller.finish_streaming()

        partial_response = partial_response.strip()
''',
"flush speech when generation is stopped"
)

replace_once(
'''    def handle_error(self, error):
        error_message = (
''',
'''    def handle_error(self, error):
        if self.voice_controller:
            self.voice_controller.cancel_streaming()

        error_message = (
''',
"cancel speech if generation fails"
)

backup = target.with_name("main_window.py.before_live_voice.bak")
if backup.exists():
    print(f"ERROR: Backup already exists: {backup}")
    print("Rename that backup before running this updater again.")
    sys.exit(3)

shutil.copy2(target, backup)
target.write_text(updated, encoding="utf-8")
print()
print("SUCCESS: main_window.py updated.")
print(f"Backup created: {backup.resolve()}")

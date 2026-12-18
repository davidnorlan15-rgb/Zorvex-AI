
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import sounddevice as sd
import pyttsx3
import winsound

from vosk import Model, KaldiRecognizer
from PySide6.QtCore import QObject, QThread, Signal, QCoreApplication


PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    PROJECT_ROOT
    / "models"
    / "vosk-model-small-en-us-0.15"
)

PIPER_MODEL = PROJECT_ROOT / "en_GB-alan-medium.onnx"
PIPER_CONFIG = PROJECT_ROOT / "en_GB-alan-medium.onnx.json"

PIPER_PYTHON = (
    PROJECT_ROOT
    / ".venv-voice"
    / "Scripts"
    / "python.exe"
)

VOICE_CACHE = PROJECT_ROOT / "data" / "voice_cache"

PIPER_VOICE_ID = "piper:en_GB-alan-medium"


class SpeechWorker(QThread):
    transcription_ready = Signal(str)
    status_changed = Signal(str)
    error_occurred = Signal(str)

    def run(self):
        if not MODEL_PATH.is_dir():
            self.error_occurred.emit(
                f"Speech model not found:\n{MODEL_PATH}"
            )
            return

        audio_queue = queue.Queue()

        try:
            model = Model(str(MODEL_PATH))
            recognizer = KaldiRecognizer(model, 16000)

            def audio_callback(indata, frames, time_info, status):
                audio_queue.put(bytes(indata))

            self.status_changed.emit("Listening...")

            with sd.RawInputStream(
                samplerate=16000,
                blocksize=8000,
                dtype="int16",
                channels=1,
                callback=audio_callback
            ):
                while not self.isInterruptionRequested():
                    try:
                        audio = audio_queue.get(timeout=0.2)
                    except queue.Empty:
                        continue

                    if recognizer.AcceptWaveform(audio):
                        result = json.loads(recognizer.Result())
                        text = result.get("text", "").strip()

                        if text:
                            self.transcription_ready.emit(text)

                result = json.loads(recognizer.FinalResult())
                text = result.get("text", "").strip()

                if text:
                    self.transcription_ready.emit(text)

        except Exception as error:
            self.error_occurred.emit(str(error))


class SpeechOutputWorker(QThread):
    speaking_changed = Signal(bool)
    voices_ready = Signal(object)
    error_occurred = Signal(str)

    def __init__(self):
        super().__init__()

        self.commands = queue.Queue()
        self.engine = None
        self.shutdown_requested = False

        self.active_process = None
        self.process_lock = threading.Lock()

        self.available_voices = []

    def run(self):
        voices = [
            ("Alan - British English (Piper)", PIPER_VOICE_ID)
        ]

        # Windows speech remains available as a fallback.
        try:
            self.engine = pyttsx3.init()

            windows_voices = [
                (voice.name, voice.id)
                for voice in self.engine.getProperty("voices")
            ]

            voices.extend(windows_voices)

        except Exception as error:
            self.engine = None
            self.error_occurred.emit(
                f"Windows speech fallback unavailable: {error}"
            )

        self.available_voices = voices
        self.voices_ready.emit(voices)

        while not self.shutdown_requested:
            try:
                command = self.commands.get(timeout=0.2)
            except queue.Empty:
                continue

            if command is None:
                break

            if command[0] != "speak":
                continue

            _, text, rate, volume, voice_id = command

            if not text.strip():
                continue

            self.speaking_changed.emit(True)

            try:
                if voice_id == PIPER_VOICE_ID:
                    self._speak_with_piper(text, rate, volume)
                else:
                    self._speak_with_windows(
                        text, rate, volume, voice_id
                    )

            except Exception as error:
                self.error_occurred.emit(str(error))

            finally:
                self.speaking_changed.emit(False)

        self._cleanup()

    def _speak_with_piper(self, text, rate, volume):
        if not PIPER_PYTHON.is_file():
            raise RuntimeError(
                "Piper Python environment was not found:\n"
                f"{PIPER_PYTHON}"
            )

        if not PIPER_MODEL.is_file():
            raise RuntimeError(
                "Piper voice model was not found:\n"
                f"{PIPER_MODEL}"
            )

        VOICE_CACHE.mkdir(parents=True, exist_ok=True)

        output_file = tempfile.NamedTemporaryFile(
            prefix="zorvex_",
            suffix=".wav",
            dir=str(VOICE_CACHE),
            delete=False
        )

        wav_path = Path(output_file.name)
        output_file.close()

        length_scale = max(
            0.70,
            min(1.50, 175.0 / max(100, rate))
        )

        command = [
            str(PIPER_PYTHON),
            "-m",
            "piper",
            "--model",
            str(PIPER_MODEL),
            "--config",
            str(PIPER_CONFIG),
            "--output_file",
            str(wav_path),
            "--length-scale",
            str(length_scale),
            "--volume",
            str(max(0.0, min(1.0, volume)))
        ]

        process = None

        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                cwd=str(PROJECT_ROOT)
            )

            with self.process_lock:
                self.active_process = process

            _, error_output = process.communicate(text)

            with self.process_lock:
                if self.active_process is process:
                    self.active_process = None

            if process.returncode != 0:
                raise RuntimeError(
                    "Piper speech generation failed:\n"
                    + (error_output or "Unknown Piper error")
                )

            if self.shutdown_requested:
                return

            if not wav_path.exists() or wav_path.stat().st_size == 0:
                raise RuntimeError(
                    "Piper did not produce an audio file."
                )

            winsound.PlaySound(
                str(wav_path),
                winsound.SND_FILENAME
            )

        finally:
            with self.process_lock:
                if self.active_process is process:
                    self.active_process = None

            if process and process.poll() is None:
                process.terminate()

            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

            try:
                wav_path.unlink(missing_ok=True)
            except OSError:
                pass

    def _speak_with_windows(self, text, rate, volume, voice_id):
        if not self.engine:
            raise RuntimeError(
                "Neither Piper nor Windows speech is available."
            )

        self.engine.setProperty("rate", rate)
        self.engine.setProperty("volume", volume)

        if voice_id:
            self.engine.setProperty("voice", voice_id)

        self.engine.say(text)
        self.engine.runAndWait()

    def speak(self, text, rate, volume, voice_id):
        self.commands.put(
            ("speak", text, rate, volume, voice_id)
        )

    def stop_current(self):
        # Remove sentences waiting in the queue.
        try:
            while True:
                self.commands.get_nowait()
        except queue.Empty:
            pass

        # Stop the current Piper process safely.
        with self.process_lock:
            process = self.active_process

        if process and process.poll() is None:
            try:
                process.terminate()
            except Exception:
                pass

        # Stop any currently playing WAV.
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass

    def shutdown(self):
        self.shutdown_requested = True
        self.stop_current()
        self.commands.put(None)

    def _cleanup(self):
        self.stop_current()

        try:
            if self.engine:
                self.engine.stop()
        except Exception:
            pass

        self.engine = None


class VoiceController(QObject):
    status_changed = Signal(str)
    transcription_ready = Signal(str)
    error_occurred = Signal(str)
    speaking_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.speech_worker = None

        self.speech_output = SpeechOutputWorker()

        self.speech_output.speaking_changed.connect(
            self.speaking_changed.emit
        )

        self.speech_output.error_occurred.connect(
            self.error_occurred.emit
        )

        self.speech_output.voices_ready.connect(
            self._on_voices_ready
        )

        self.available_voices = []

        self.speech_rate = 175
        self.speech_volume = 1.0
        self.voice_id = PIPER_VOICE_ID

        self._stream_buffer = ""
        self._streaming = False

        self.speech_output.start()

        app = QCoreApplication.instance()

        if app:
            app.aboutToQuit.connect(self.shutdown)

    def _on_voices_ready(self, voices):
        self.available_voices = list(voices or [])

        if not self.voice_id:
            self.voice_id = PIPER_VOICE_ID

    def _find_british_voice_id(self):
        return PIPER_VOICE_ID

    # Speech input

    def start_listening(self):
        if self.speech_worker and self.speech_worker.isRunning():
            return

        self.speech_worker = SpeechWorker()

        self.speech_worker.transcription_ready.connect(
            self.transcription_ready.emit
        )

        self.speech_worker.status_changed.connect(
            self.status_changed.emit
        )

        self.speech_worker.error_occurred.connect(
            self.error_occurred.emit
        )

        self.speech_worker.finished.connect(
            lambda: self.status_changed.emit("Ready")
        )

        self.speech_worker.start()

    def stop_listening(self):
        if self.speech_worker and self.speech_worker.isRunning():
            self.speech_worker.requestInterruption()
            self.status_changed.emit("Stopping microphone...")

    # Speech output

    def speak(self, text):
        if not text or not text.strip():
            return

        if not self.speech_output.isRunning():
            self.error_occurred.emit(
                "Speech output is not running."
            )
            return

        self.speech_output.speak(
            text,
            self.speech_rate,
            self.speech_volume,
            self.voice_id
        )

    def begin_streaming(self):
        self._stream_buffer = ""
        self._streaming = True

    def feed_streaming_text(self, text):
        if not self._streaming or not text:
            return

        self._stream_buffer += text

        while True:
            match = re.search(
                r"(?<=[.!?])\s+",
                self._stream_buffer
            )

            if not match:
                break

            sentence = self._stream_buffer[:match.start()].strip()

            self._stream_buffer = (
                self._stream_buffer[match.end():]
            )

            self._queue_clean_sentence(sentence)

    def finish_streaming(self):
        if not self._streaming:
            return

        remaining = self._stream_buffer.strip()

        self._stream_buffer = ""
        self._streaming = False

        self._queue_clean_sentence(remaining)

    def cancel_streaming(self):
        self._stream_buffer = ""
        self._streaming = False
        self.stop_speaking()

    def _queue_clean_sentence(self, text):
        if not text:
            return

        if text.startswith("```") or text.endswith("```"):
            return

        # Remove inline code formatting.
        text = re.sub(r"`([^`]+)`", r"\1", text)

        # Keep link descriptions, not URLs.
        text = re.sub(
            r"!?\[([^\]]+)\]\([^)]+\)",
            r"\1",
            text
        )

        # Remove common Markdown formatting.
        text = re.sub(r"[*_>#~]", "", text)

        text = re.sub(r"\s+", " ", text).strip()

        if text:
            self.speak(text)

    def stop_speaking(self):
        if self.speech_output.isRunning():
            self.speech_output.stop_current()

    # Voice settings

    def set_rate(self, value):
        self.speech_rate = max(
            100,
            min(250, int(value))
        )

    def set_volume(self, value):
        self.speech_volume = max(
            0.0,
            min(1.0, float(value))
        )

    def get_voices(self):
        return list(self.available_voices)

    def set_voice(self, voice_id):
        self.voice_id = str(
            voice_id or PIPER_VOICE_ID
        )

    def shutdown(self):
        self.stop_listening()

        if self.speech_worker and self.speech_worker.isRunning():
            self.speech_worker.requestInterruption()
            self.speech_worker.wait(1500)

        if self.speech_output:
            self.speech_output.shutdown()

            if self.speech_output.isRunning():
                self.speech_output.wait(5000)


import cv2
import mediapipe as mp
import pyautogui
import time
import json

from pathlib import Path

try:
    from app.core.gestures.gesture_config import GestureConfig
except ModuleNotFoundError:
    from gesture_config import GestureConfig


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONTROL_FILE = PROJECT_ROOT / "data" / "gestures" / "control.json"
STATUS_FILE = PROJECT_ROOT / "data" / "gestures" / "status.json"


class GestureController:

    CONNECTIONS = [
        (0, 1), (1, 2), (2, 3), (3, 4),
        (0, 5), (5, 6), (6, 7), (7, 8),
        (5, 9), (9, 10), (10, 11), (11, 12),
        (9, 13), (13, 14), (14, 15), (15, 16),
        (13, 17), (17, 18), (18, 19), (19, 20),
        (0, 17)
    ]

    def __init__(self):
        self.config = GestureConfig()

        self.camera = None
        self.landmarker = None
        self.running = False
        self.paused = True

        self.screen_width, self.screen_height = pyautogui.size()

        self.model_path = (
            Path(__file__).resolve().parent
            / "hand_landmarker.task"
        )

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Hand model not found: {self.model_path}"
            )

        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(self.model_path)
            ),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.6,
            min_tracking_confidence=0.6
        )

        self.landmarker = (
            mp.tasks.vision.HandLandmarker.create_from_options(
                options
            )
        )

        self.last_click = 0
        self.last_pinch = False
        self.last_fist = False
        self.last_navigation = 0
        self.last_scroll_y = None

        self.smooth_x = self.screen_width // 2
        self.smooth_y = self.screen_height // 2

        # Keep the emergency corner stop enabled.
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.01

        CONTROL_FILE.parent.mkdir(parents=True, exist_ok=True)

    def write_status(self, status, message=""):
        try:
            STATUS_FILE.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            temporary = STATUS_FILE.with_suffix(".tmp")

            temporary.write_text(
                json.dumps({
                    "status": status,
                    "message": message,
                    "updated_at": time.time()
                }),
                encoding="utf-8"
            )

            temporary.replace(STATUS_FILE)

        except Exception:
            pass

    def read_control_command(self):
        if not CONTROL_FILE.exists():
            return None

        try:
            command_data = json.loads(
                CONTROL_FILE.read_text(encoding="utf-8")
            )

            CONTROL_FILE.unlink(missing_ok=True)

            return command_data.get("command")

        except (OSError, json.JSONDecodeError):
            return None

    def process_control_command(self):
        command = self.read_control_command()

        if command == "pause":
            self.paused = True
            self.reset_gesture_state()
            self.write_status("paused")
            print("Desktop control paused.")

        elif command == "resume":
            self.paused = False
            self.reset_gesture_state()
            self.write_status("active")
            print("Desktop control resumed.")

        elif command == "stop":
            self.running = False
            self.write_status("stopping")
            print("Stop requested.")

    def reset_gesture_state(self):
        self.last_pinch = False
        self.last_fist = False
        self.last_scroll_y = None

    def distance(self, a, b):
        return (
            (a.x - b.x) ** 2
            + (a.y - b.y) ** 2
        ) ** 0.5

    def detect_gesture(self, landmarks):
        fingers = [
            landmarks[8].y < landmarks[6].y,
            landmarks[12].y < landmarks[10].y,
            landmarks[16].y < landmarks[14].y,
            landmarks[20].y < landmarks[18].y
        ]

        pinch = self.distance(landmarks[4], landmarks[8])

        if pinch < 0.05:
            return "PINCH"

        if all(fingers):
            return "OPEN PALM"

        if fingers[0] and fingers[1] and not any(fingers[2:]):
            return "TWO FINGERS"

        if fingers[0] and not any(fingers[1:]):
            return "POINTING"

        if not any(fingers):
            return "FIST"

        return "OTHER"

    def draw_hand(self, frame, landmarks):
        height, width, _ = frame.shape
        points = []

        for landmark in landmarks:
            points.append((
                int(landmark.x * width),
                int(landmark.y * height)
            ))

        for start, end in self.CONNECTIONS:
            cv2.line(
                frame,
                points[start],
                points[end],
                (180, 140, 255),
                2
            )

        for point in points:
            cv2.circle(
                frame,
                point,
                5,
                (0, 255, 120),
                -1
            )

    def move_pointer(self, landmark):
        margin = 0.08

        x = max(
            0,
            min(1, (landmark.x - margin) / (1 - 2 * margin))
        )

        y = max(
            0,
            min(1, (landmark.y - margin) / (1 - 2 * margin))
        )

        target_x = int(x * (self.screen_width - 1))
        target_y = int(y * (self.screen_height - 1))

        sensitivity = self.config.get("sensitivity", 1.0)
        smoothing = min(0.5, 0.25 * sensitivity)

        self.smooth_x += (
            target_x - self.smooth_x
        ) * smoothing

        self.smooth_y += (
            target_y - self.smooth_y
        ) * smoothing

        pyautogui.moveTo(
            int(self.smooth_x),
            int(self.smooth_y)
        )

    def handle_gesture(self, gesture, landmarks):
        if gesture == "OPEN PALM":
            self.paused = True
            self.reset_gesture_state()
            self.write_status("paused")
            return

        if self.paused:
            return

        if (
            gesture == "POINTING"
            and self.config.gesture_enabled("cursor")
        ):
            self.move_pointer(landmarks[8])

        elif (
            gesture == "PINCH"
            and self.config.gesture_enabled("click")
        ):
            if (
                not self.last_pinch
                and time.time() - self.last_click > 0.5
            ):
                pyautogui.click()
                self.last_click = time.time()

        elif (
            gesture == "TWO FINGERS"
            and self.config.gesture_enabled("scroll")
        ):
            current_y = landmarks[9].y

            if self.last_scroll_y is not None:
                delta = self.last_scroll_y - current_y

                if abs(delta) > 0.015:
                    pyautogui.scroll(int(delta * 100))

            self.last_scroll_y = current_y

        elif (
            gesture == "FIST"
            and self.config.gesture_enabled("app_switch")
        ):
            if (
                not self.last_fist
                and time.time() - self.last_navigation > 1.0
            ):
                pyautogui.hotkey("alt", "tab")
                self.last_navigation = time.time()

            self.last_scroll_y = None

        else:
            self.last_scroll_y = None

        self.last_pinch = gesture == "PINCH"
        self.last_fist = gesture == "FIST"

    def draw_status(self, frame, gesture):
        status = "PAUSED" if self.paused else "ACTIVE"

        cv2.rectangle(
            frame,
            (10, 10),
            (480, 145),
            (25, 25, 40),
            -1
        )

        cv2.putText(
            frame,
            "ZORVEX DESKTOP CONTROL",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (180, 140, 255),
            2
        )

        cv2.putText(
            frame,
            f"Gesture: {gesture}",
            (20, 62),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 255, 120),
            2
        )

        cv2.putText(
            frame,
            f"Status: {status}",
            (20, 89),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1
        )

        cv2.putText(
            frame,
            "SPACE: Toggle | Q: Exit",
            (20, 115),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.43,
            (255, 255, 255),
            1
        )

        cv2.putText(
            frame,
            "Control from Zorvex AI or use the window keys",
            (20, 135),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.36,
            (200, 200, 200),
            1
        )

    def start(self):
        camera_index = self.config.get("camera_index", 0)

        self.write_status("starting")

        self.camera = cv2.VideoCapture(camera_index)

        if not self.camera.isOpened():
            self.write_status(
                "error",
                f"Could not access webcam at index {camera_index}."
            )
            self.stop()
            raise RuntimeError(
                f"Could not access webcam at index {camera_index}."
            )

        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        self.running = True
        self.paused = True

        self.write_status("paused")

        print("Zorvex Desktop Control started.")
        print("Controller starts PAUSED.")
        print("SPACE: activate/pause")
        print("Point: move cursor | Pinch: click")
        print("Two fingers: scroll | Fist: switch application")
        print("Open palm: pause | Q: exit")
        print(f"Settings: {self.config.config_file}")

        try:
            while self.running:
                self.process_control_command()

                if not self.running:
                    break

                success, frame = self.camera.read()

                if not success:
                    raise RuntimeError(
                        "The webcam stopped providing frames."
                    )

                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb
                )

                timestamp = time.monotonic_ns() // 1_000_000

                result = self.landmarker.detect_for_video(
                    image,
                    timestamp
                )

                gesture = "NO HAND DETECTED"

                if result.hand_landmarks:
                    landmarks = result.hand_landmarks[0]

                    gesture = self.detect_gesture(landmarks)
                    self.draw_hand(frame, landmarks)

                    self.handle_gesture(gesture, landmarks)

                else:
                    self.reset_gesture_state()

                self.draw_status(frame, gesture)

                cv2.imshow(
                    "Zorvex Desktop Control",
                    frame
                )

                key = cv2.waitKey(1) & 0xFF

                if key == ord("q"):
                    self.running = False
                    break

                elif key == ord(" "):
                    self.paused = not self.paused
                    self.reset_gesture_state()

                    self.write_status(
                        "paused" if self.paused else "active"
                    )

                    print(
                        "Desktop control:",
                        "PAUSED" if self.paused else "ACTIVE"
                    )

                status = "paused" if self.paused else "active"
                self.write_status(status)

        except pyautogui.FailSafeException:
            print("Emergency stop activated.")
            self.write_status(
                "stopped",
                "Emergency mouse-corner stop activated."
            )

        except Exception as error:
            print(f"Desktop control error: {error}")
            self.write_status("error", str(error))

        finally:
            self.stop()

    def stop(self):
        self.running = False

        if self.camera:
            self.camera.release()
            self.camera = None

        if self.landmarker:
            self.landmarker.close()
            self.landmarker = None

        cv2.destroyAllWindows()

        self.write_status("stopped")
        print("Zorvex Desktop Control stopped.")


if __name__ == "__main__":
    GestureController().start()

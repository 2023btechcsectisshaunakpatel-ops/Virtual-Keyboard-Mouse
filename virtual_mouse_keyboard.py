"""
Virtual Mouse + Keyboard using hand tracking (OpenCV + MediaPipe)

RIGHT HAND -> controls the mouse cursor.
    - Index fingertip position moves the cursor.
    - Pinch (thumb tip + index tip touching) = left click.

LEFT HAND -> controls an on-screen virtual keyboard.
    - Move index fingertip over a key to highlight it.
    - Pinch (thumb tip + index tip touching) = press that key.

Requires the same environment style as the steering wheel project
(mediapipe pinned to a working version + a 3.11 venv). See setup notes
at the bottom of this file.
"""

import cv2
import mediapipe as mp
import pyautogui
import ctypes
try:
    ctypes.windll.user32.SetProcessDPIAware()
except Exception:
    pass
import math
import time

# ----------------------------- CONFIG -----------------------------------

CAM_INDEX = 0
FRAME_W, FRAME_H = 960, 540          # webcam capture size
PINCH_THRESHOLD = 35                 # px distance to count as a pinch
CLICK_COOLDOWN = 0.35                # seconds between repeat clicks/keys
SMOOTHING = 0.35                     # 0 = no smoothing, closer to 1 = smoother/slower
MOUSE_MARGIN = 100                   # frame margin (px) treated as the "active"
                                      # mouse zone, so you don't need to reach
                                      # the literal camera edges

SCREEN_W, SCREEN_H = pyautogui.size()
pyautogui.FAILSAFE = False           # moving to corner won't abort the script

# --------------------------- KEYBOARD LAYOUT -----------------------------

KEY_ROWS = [
    list("1234567890"),
    list("QWERTYUIOP"),
    list("ASDFGHJKL"),
    list("ZXCVBNM"),
    ["SPACE", "BACKSPACE", "ENTER"],
]

KEY_W, KEY_H = 55, 55
KEY_GAP = 8
KB_ORIGIN_X, KB_ORIGIN_Y = 20, 20     # top-left corner of the keyboard, drawn
                                       # directly on the video frame

PYAUTOGUI_KEY = {
    "SPACE": "space",
    "BACKSPACE": "backspace",
    "ENTER": "enter",
}


def build_key_boxes():
    """Precompute (label, x1, y1, x2, y2) for every key."""
    boxes = []
    y = KB_ORIGIN_Y
    for row in KEY_ROWS:
        x = KB_ORIGIN_X
        for label in row:
            w = KEY_W * 2 if label in PYAUTOGUI_KEY else KEY_W
            boxes.append((label, x, y, x + w, y + KEY_H))
            x += w + KEY_GAP
        y += KEY_H + KEY_GAP
    return boxes


KEY_BOXES = build_key_boxes()


def key_at(px, py):
    for label, x1, y1, x2, y2 in KEY_BOXES:
        if x1 <= px <= x2 and y1 <= py <= y2:
            return label, x1, y1, x2, y2
    return None, None, None, None, None


def draw_keyboard(frame, hover_label=None):
    for label, x1, y1, x2, y2 in KEY_BOXES:
        active = label == hover_label
        color = (0, 200, 255) if active else (70, 70, 70)
        thickness = -1 if active else 1
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
        text = label if len(label) <= 2 else label[:2]
        cv2.putText(frame, text, (x1 + 8, y2 - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (0, 0, 0) if active else (255, 255, 255), 1)


def dist(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def main():
    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(
        max_num_hands=2,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.6,
    )
    mp_draw = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(CAM_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)

    prev_mouse_x, prev_mouse_y = pyautogui.position()
    last_click_time = 0.0
    last_key_time = 0.0
    last_key_pressed = ""

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        frame = cv2.flip(frame, 1)  # mirror view (selfie-style)
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)

        hover_label = None

        if result.multi_hand_landmarks and result.multi_handedness:
            for landmarks, handedness in zip(
                result.multi_hand_landmarks, result.multi_handedness
            ):
                label = handedness.classification[0].label  # "Left" / "Right"
                mp_draw.draw_landmarks(frame, landmarks, mp_hands.HAND_CONNECTIONS)

                lm = landmarks.landmark
                index_tip = (int(lm[8].x * w), int(lm[8].y * h))
                thumb_tip = (int(lm[4].x * w), int(lm[4].y * h))
                pinch_dist = dist(index_tip, thumb_tip)
                is_pinching = pinch_dist < PINCH_THRESHOLD

                cv2.circle(frame, index_tip, 8, (255, 0, 255), -1)
                cv2.circle(frame, thumb_tip, 8, (255, 0, 255), -1)
                if is_pinching:
                    cv2.line(frame, index_tip, thumb_tip, (0, 255, 0), 2)

                # --- RIGHT HAND: mouse ---
                if label == "Right":
                    x1, y1 = MOUSE_MARGIN, MOUSE_MARGIN
                    x2, y2 = w - MOUSE_MARGIN, h - MOUSE_MARGIN
                    cx = min(max(index_tip[0], x1), x2)
                    cy = min(max(index_tip[1], y1), y2)

                    screen_x = (cx - x1) / (x2 - x1) * SCREEN_W
                    screen_y = (cy - y1) / (y2 - y1) * SCREEN_H

                    smooth_x = prev_mouse_x + (screen_x - prev_mouse_x) * (1 - SMOOTHING)
                    smooth_y = prev_mouse_y + (screen_y - prev_mouse_y) * (1 - SMOOTHING)
                    pyautogui.moveTo(smooth_x, smooth_y)
                    prev_mouse_x, prev_mouse_y = smooth_x, smooth_y

                    now = time.time()
                    if is_pinching and (now - last_click_time) > CLICK_COOLDOWN:
                        pyautogui.click()
                        last_click_time = now
                        cv2.putText(frame, "CLICK", (w - 150, 40),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

                # --- LEFT HAND: keyboard ---
                elif label == "Left":
                    label_key, *_ = key_at(*index_tip)
                    hover_label = label_key

                    now = time.time()
                    if label_key and is_pinching and (now - last_key_time) > CLICK_COOLDOWN:
                        if label_key in PYAUTOGUI_KEY:
                            pyautogui.press(PYAUTOGUI_KEY[label_key])
                        else:
                            pyautogui.press(label_key.lower())
                        last_key_time = now
                        last_key_pressed = label_key

        draw_keyboard(frame, hover_label)

        if last_key_pressed:
            cv2.putText(frame, f"Last key: {last_key_pressed}", (20, h - 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)

        cv2.putText(frame, "Right hand = mouse | Left hand = keyboard | 'q' to quit",
                    (20, h - 45), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        cv2.imshow("Virtual Mouse + Keyboard", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

# ---------------------------------------------------------------------
# SETUP NOTES (matches your steering wheel project environment)
# ---------------------------------------------------------------------
# 1. Use your existing 3.11 venv:
#      C:\Users\Shaunak Patel\Downloads\steering_env\Scripts\activate
#
# 2. Install the extra dependency (mediapipe==0.10.14 should already be
#    installed and pinned from the steering wheel project):
#      pip install pyautogui --break-system-packages
#
# 3. Run with the full python path if `python` isn't on PATH:
#      & "C:\Users\Shaunak Patel\AppData\Roaming\uv\python\cpython-3.14.6-windows-x86_64-none\python.exe" virtual_mouse_keyboard.py
#    (but since this needs mediapipe, prefer running it FROM inside the
#    activated steering_env so it uses that Python 3.11 interpreter instead)
#
# 4. Tune PINCH_THRESHOLD / MOUSE_MARGIN / SMOOTHING at the top of the file
#    if the cursor feels jittery or the pinch is too sensitive/insensitive.
# ---------------------------------------------------------------------

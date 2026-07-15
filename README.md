# Virtual Mouse + Keyboard 🖐️🖱️⌨️

Control your mouse and type on your keyboard using just your hands and a webcam — no physical mouse or keyboard needed. Built with Python, OpenCV, and MediaPipe.

## How it works

- **Right hand → Mouse**
  Your index fingertip moves the cursor. Pinch your thumb and index finger together to left-click.

- **Left hand → Keyboard**
  An on-screen QWERTY keyboard is drawn over the webcam feed. Hover your index finger over a key to highlight it, then pinch thumb + index to "press" it — it actually types into whatever window is focused.

## Demo

*(Add a GIF or screenshot of it in action here)*

## Tech stack

- Python
- [OpenCV](https://opencv.org/) — webcam capture + rendering the on-screen keyboard
- [MediaPipe Hands](https://developers.google.com/mediapipe) — real-time hand landmark tracking
- [PyAutoGUI](https://pyautogui.readthedocs.io/) — sending actual mouse moves/clicks and keystrokes to the OS

## Setup

```bash
# 1. Create and activate a virtual environment (Python 3.11 recommended)
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate  # macOS/Linux

# 2. Install dependencies
pip install opencv-python mediapipe==0.10.14 pyautogui

# 3. Run it
python virtual_mouse_keyboard.py
```

> Note: `mediapipe==0.10.14` is pinned deliberately — newer versions have had regressions with hand tracking in some setups.

## Usage

1. Run the script — a window titled **"Virtual Mouse + Keyboard"** opens showing your webcam feed.
2. Hold up your **right hand** to control the cursor. Pinch to click.
3. Hold up your **left hand** near the on-screen keyboard (top-left of the window) to type. Pinch to press a key.
4. Press **`q`** to quit.

## Tuning

A few constants at the top of `virtual_mouse_keyboard.py` you can adjust:

| Constant | What it does |
|---|---|
| `PINCH_THRESHOLD` | How close thumb + index need to be (in px) to register as a pinch |
| `CLICK_COOLDOWN` | Minimum time between repeated clicks/key presses |
| `SMOOTHING` | Cursor movement smoothing (higher = smoother but laggier) |
| `MOUSE_MARGIN` | How much of the frame edge counts as the "active" mouse zone |

## Related project

This builds on the same hand-tracking approach used in my [Virtual Steering Wheel](#) project.

## License

MIT

# No LLM functionality yet. Priority is mGBA HTTP connection

import requests, json, base64, time, logging
from io import BytesIO

import pyautogui
from pyautogui import ImageNotFoundException

from config import LLM_API, EMU_API, GAME_NAME, GAME_PATH

SCREEN_X = -7
SCREEN_Y = 58
SCREEN_WIDTH = 240
SCREEN_HEIGHT = 160
SCALE_FACTOR = 2
FRAMERATE = 60
BUTTONS = ["A", "B", "Start", "Select", "Up", "Down", "Left", "Right", "L", "R"]
SYSTEM_PROMPT = """You are playing """ + GAME_NAME + """. Your goal is to beat the game.

You can send a button press to the game by writing a function call for button_press. For example, to start the game you would write:
{
    "function": "button_press",
    "button": "Start"
}

You can choose to press one button from the following options: [A, B, Start, Select, Up, Down, Left, Right, L, R]
"""
# Omitted for now
"""You will need to use button_hold when you want to perform an action that takes time such as running. For example, to run to the left for 3 seconds, you would write:
{
    "function": "button_hold",
    "button": "Left",
    "duration": 3
}
"""

logger = logging.getLogger(__name__)
logger.setLevel("INFO")

# --- Screenshot

# return location of mgba window
def get_mgba_location():
    try:
        mgba_location = pyautogui.locateOnScreen("images/mgba_icon.png")
        print(f"mGBA location: {mgba_location}")
        return mgba_location
    except ImageNotFoundException:
        logger.error("Cannot find mGBA. Please ensure the mGBA window is visible")

# return screenshot of mgba screen
def take_screenshot(mgba_location):
    x = mgba_location.left + SCREEN_X
    y = mgba_location.top + SCREEN_Y
    region = (int(x), int(y), SCREEN_WIDTH * SCALE_FACTOR, SCREEN_HEIGHT * SCALE_FACTOR)
    screenshot = pyautogui.screenshot(region=region)
    return screenshot

# convert screenshot to base64
def encode_screenshot(screenshot):
    buffered = BytesIO()
    screenshot.save(buffered, format="PNG")
    screenshot64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
    return screenshot64

# --- Emu Core

# initialize emulator via API
def initialize_emulator():
    requests.post(f"{EMU_API}/mgba-http/extension/loadfile?path={GAME_PATH}")
    logger.info(f"Loaded {GAME_NAME} from {GAME_PATH}")

# reset game to starting state, assuming slot 0 is available
def reset_state():
    requests.post(f"{EMU_API}/core/loadstateslot?slot=1")
    logger.info("Reset to slot 1")

# --- Conversion

# convert seconds to number of frames
def seconds_to_frames(seconds):
    return seconds * FRAMERATE

# convert number of frames to seconds
def frames_to_seconds(frames):
    return frames / FRAMERATE

# --- Button

# send button press to the emulator and wait for some time
def button_tap(button, seconds=0.1):
    requests.post(f"{EMU_API}/mgba-http/button/tap?key={button}")
    time.sleep(seconds)

# send button hold to the emulator for some time
def button_hold(button, seconds=0.1):
    frames = seconds_to_frames(seconds)
    requests.post(f"{EMU_API}/mgba-http/button/hold?key={button}&duration={frames}")
    time.sleep(seconds)

#mgba = get_mgba_location()
#screenshot = take_screenshot(mgba)
#screenshot.show()

initialize_emulator()

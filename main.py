import requests, json, base64, time, logging
from io import BytesIO

import pyautogui
from pyautogui import ImageNotFoundException

from config import LLM_API, EMU_API, GAME_NAME, GAME_PATH

SCREEN_X = -7
SCREEN_Y = 58
SCREEN_WIDTH = 240
SCREEN_HEIGHT = 160
SCALE_FACTOR = 2 # should match mGBA frame size
FRAMERATE = 60
BUTTONS = ["A", "B", "Start", "Select", "Up", "Down", "Left", "Right", "L", "R"]
MAX_ACTIONS = 5
SYSTEM_PROMPT = """You are playing """ + GAME_NAME + """. Your goal is to beat the game.

You can send a button press to the game by writing a function call for button_press. For example, to start the game you would write:
{
    "function": "button_press",
    "button": "Start"
}
""" + """
You will need to use button_hold when you want to perform an action that takes time such as running. For example, to run to the left for 3 seconds, you would write:
{
    "function": "button_hold",
    "button": "Left",
    "duration": 3
}
""" + """
You can choose to press one button from the following options: [A, B, Start, Select, Up, Down, Left, Right, L, R]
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

# add to screenshots list, remove oldest if full
def add_screenshot(mgba, screenshots):
    s = take_screenshot(mgba)
    if len(screenshots) >= MAX_ACTIONS:
        screenshots.pop(0)
    screenshots.append(s)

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
    print(f"Loaded {GAME_NAME} from {GAME_PATH}")

# reset game to starting state, assuming slot 0 is available
def reset_state():
    requests.post(f"{EMU_API}/core/loadstateslot?slot=1")
    print("Reset to slot 1")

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

# --- LLM

# call a button function based on the LLM response content, return whether success or not
def parse_function_call(response):
    content = response['choices'][0]['message']['content']
    try:
        content = json.loads(content)
        function = content['function']
        button = content['button']
        if function == "button_press":
            if button in BUTTONS:
                button_tap(button)
                print(f"Calling button_tap with key={button}")
                return True
            else:
                logger.error("Invalid button code, skipping function call")
                return False
        elif function == "button_hold":
            duration = int(content['duration'])
            if button in BUTTONS:
                button_hold(button, duration)
                print(f"Calling button_hold with key={button}, duration={duration}")
                return True
        else:
            logger.error("Invalid function, skipping function call")
            return False
    except ValueError:
        logger.error("Invalid format, skipping function call")
        return False
    except KeyError:
        logger.error("Missing argument, skipping function call")
        return False

# construct message data for VLM
def prepare_messages(screenshots, action_history):
    messages = {
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]
    }

    for i in range(len(screenshots)):
        s64 = encode_screenshot(screenshots[i])
        user_turn = {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{s64}"
                    }
                }
            ]
        }
        messages['messages'].append(user_turn)
        if i < len(screenshots) - 1: # Don't add last action
            action = action_history[i]['choices'][0]['message']['content']
            assistant_turn = {
                "role": "assistant",
                "content": action
            }
            messages['messages'].append(assistant_turn)

    return messages

# send screenshot to get LLM response
def get_llm_response(screenshots, action_history):
    json = prepare_messages(screenshots, action_history)
    response = requests.post(f"{LLM_API}/chat/completions", json=json)
    response = response.json()
    print(response['choices'][0]['message']['content'])
    return response

# add to action history, remove oldest if full
def add_action(screenshots, action_history):
    response = get_llm_response(screenshots, action_history)
    if len(action_history) >= MAX_ACTIONS:
        action_history.pop(0)
    action_history.append(response)

# --- Main

# agent loop
def run_agent():
    mgba = get_mgba_location()
    screenshots = []
    action_history = []
    if mgba:
        while True:
            add_screenshot(mgba, screenshots)
            add_action(screenshots, action_history)
            parse_function_call(action_history[-1])

def main():
    initialize_emulator()
    reset_state()
    run_agent()
    
main()

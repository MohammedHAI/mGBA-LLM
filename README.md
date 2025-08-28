# VLM Agent for playing GBA Games
Inspired by projects like Claude Plays Pokemon and Gemini Plays Pokemon. This is a python program for running an AI Agent that plays GBA games using vision and function calling.
 
## Details
The agent loop is as follows:

1. VLM gets a screenshot of the game
2. VLM calls a function to perform an action
3. Emulator performs the action in the game

The system prompt is found in main.py
 
## Setup
1. Create a config.py file and add the following constants:

```python
LLM_API = "http://localhost:5001/v1" # points to OpenAI-Compatible API
EMU_API = "http://localhost:5000" # points to mGBA-http API
GAME_NAME = "Game Name" # used by system prompt
GAME_PATH = "Path/To/Game/File" # game file for the emulator to load
```

2. Install mGBA and follow the [setup guide for mGBA-http](https://github.com/nikouu/mGBA-http/#quick-start-guide)
3. Start mGBA + mGBA-http, start your LLM Server, then run main.py
"""
config.py
App configuration.

The Gemini API key is entered by the user in the app's sidebar (it's
kept only for the current browser session and never written to disk).
This file just holds settings that aren't user-facing, like the model.
"""

# --- Gemini model used for every request -----------------------------------
# Fixed here instead of a picker in the UI. Change this if you ever want a
# different model — the whole app will pick it up automatically.
MODEL_NAME = "gemini-3.5-flash-lite"
# ---------------------------------------------------------------------------
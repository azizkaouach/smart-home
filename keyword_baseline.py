"""BASELINE: plain keyword matching, with no learning and no linguistics.

The website no longer uses interpret(). We keep it to measure what the classifier
improves. It ignores meaning, so for example:

    "Don't open the window"   -> opens the window   (ignores negation)
    "The window won't open!"  -> opens the window   (misses the complaint)
"""
import re

DEVICE_WORDS = {
    "window": "window", "door": "door", "oven": "oven",
    "light": "lights", "lights": "lights", "lamp": "lights", "lamps": "lights",
    "thermostat": "thermostat", "heating": "thermostat", "temperature": "thermostat",
}
ACTION_WORDS = {
    "lights": {"on": "on", "off": "off"},
    "oven": {"on": "on", "off": "off"},
    "window": {"open": "open", "close": "close", "shut": "close"},
    "door": {"open": "open", "close": "close", "shut": "close"},
    "thermostat": {"up": "up", "raise": "up", "increase": "up",
                   "down": "down", "lower": "down", "decrease": "down"},
}
# Used only when no device is named: "It's freezing in here".
FEELING_WORDS = {
    "freezing": "up", "cold": "up", "chilly": "up",
    "hot": "down", "boiling": "down", "warm": "down",
}


def interpret(text):
    """Return the device, action and room, plus the words that decided it."""
    lowered = text.lower()
    words = re.findall(r"[a-z']+", lowered)
    room = next((r for r in ("living room", "kitchen") if r in lowered), None)

    for device_word in words:
        device = DEVICE_WORDS.get(device_word)
        if device is None:
            continue
        for action_word in words:
            action = ACTION_WORDS[device].get(action_word)
            if action:
                return {"device": device, "action": action,
                        "room": room if device == "lights" else None,
                        "matched": [action_word, device_word]}

    for word in words:
        if word in FEELING_WORDS:
            return {"device": "thermostat", "action": FEELING_WORDS[word],
                    "room": None, "matched": [word]}

    return {"device": None, "action": None, "room": None, "matched": []}


def intent(text):
    """The same answer, written as one of the classifier's intents."""
    result = interpret(text)
    if result["device"] is None:
        return "unrelated"
    device = "heat" if result["device"] == "thermostat" else result["device"]
    return f"{device}_{result['action']}"

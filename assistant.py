"""PLACEHOLDER language understanding: plain keyword matching.

It exists so the web page can be tried before the real NLP is built. It looks
for words and ignores meaning, so it gets many sentences wrong:

    "Don't open the window"   -> opens the window   (ignores negation)
    "The window won't open!"  -> opens the window   (misses the complaint)

Step 2 replaces interpret() with a trained classifier, and step 3 adds the
linguistic rules. Keep the same return format and nothing else has to change.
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


def reply_for(result, state):
    """The sentence the assistant says back."""
    device, action = result["device"], result["action"]
    if device is None:
        return "I didn't understand that. What would you like me to change?"
    if device == "thermostat":
        return f"The thermostat is now at {state['thermostat']}°C."
    if device == "lights":
        where = f"{result['room']} light is" if result["room"] else "lights are"
        return f"The {where} now {action}."
    return f"The {device} is now {state[device]}."

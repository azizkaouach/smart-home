"""Understands a sentence and writes the reply.

The classifiers guess first. With linguistics on, the rules then check the guess
and may correct it. With linguistics off, the guess is used as it is.
"""
import re
from functools import lru_cache

from classifier import CHOSEN_ALPHA, CHOSEN_FEATURES, build, load
from house import ROOMS
from keyword_baseline import DEVICE_WORDS
from rules import analyse

# Below this confidence the house asks instead of acting (see compare_models.py).
MINIMUM_CONFIDENCE = 0.40

ACTIONS = {
    "lights_on": ("lights", "on"), "lights_off": ("lights", "off"),
    "window_open": ("window", "open"), "window_close": ("window", "close"),
    "door_open": ("door", "open"), "door_close": ("door", "close"),
    "oven_on": ("oven", "on"), "oven_off": ("oven", "off"),
    "heat_up": ("thermostat", "up"), "heat_down": ("thermostat", "down"),
}


@lru_cache
def models():
    """Train both classifiers once, the first time they are needed."""
    rows = load("training.csv")
    texts = [row["text"] for row in rows]
    return {target: build(CHOSEN_FEATURES, CHOSEN_ALPHA).fit(texts, [row[target] for row in rows])
            for target in ("intent", "sentiment")}


def classify(text):
    """Return the most likely intent, how sure the model is, and the sentiment."""
    chances = models()["intent"].predict_proba([text])[0]
    best = chances.argmax()
    return (str(models()["intent"].classes_[best]), float(chances[best]),
            str(models()["sentiment"].predict([text])[0]))


def interpret(text, linguistics=True):
    guess, confidence, guessed_sentiment = classify(text)
    rules = analyse(text) if linguistics else {"act": None, "intent": None, "sentiment": None, "reasons": []}
    intent = rules["intent"] or guess
    sentiment = rules["sentiment"] or guessed_sentiment
    lowered = text.lower()
    words = re.findall(r"[a-z]+", lowered)
    mentioned = next((DEVICE_WORDS[word] for word in words if word in DEVICE_WORDS), None)
    sure = rules["intent"] is not None or confidence >= MINIMUM_CONFIDENCE
    device, action = ACTIONS.get(intent, (None, None)) if sure else (None, None)
    return {
        "linguistics": linguistics,
        "guess": guess, "confidence": confidence, "guessed_sentiment": guessed_sentiment,
        "act": rules["act"], "reasons": rules["reasons"],
        "intent": intent, "sure": sure, "sentiment": sentiment,
        "device": device, "action": action, "mentioned": mentioned,
        "room": next((room for room in ROOMS if room in lowered), None),
    }


def describe(device, state):
    if device == "lights":
        return " and ".join(f"the {room} light is {value}" for room, value in state["lights"].items())
    if device == "thermostat":
        return f"the thermostat is at {state['thermostat']}°C"
    return f"the {device} is {state[device]}"


def sentence(text):
    return text[0].upper() + text[1:] + "."


def reply_for(result, state):
    """The sentence the assistant says back."""
    intent, mentioned = result["intent"], result["mentioned"]
    opening = "I'm sorry about that. " if result["sentiment"] == "negative" else ""

    if not result["sure"]:
        return opening + "I'm not sure what you mean. What would you like me to do?"
    if result["device"] == "lights" and result["room"]:
        return opening + f"The {result['room']} light is now {result['action']}."
    if result["device"]:
        return opening + sentence(describe(result["device"], state))
    if intent == "ask_state":
        devices = [mentioned] if mentioned else ["window", "door", "oven", "lights", "thermostat"]
        return opening + sentence(", ".join(describe(device, state) for device in devices))
    if intent == "report_problem":
        about = f"the {mentioned}" if mentioned else "it"
        return f"I'm sorry about that. What would you like me to do about {about}?"
    if intent == "forbid":
        return opening + "Okay, I won't change anything."
    if intent == "praise":
        return "Thank you, I'm glad you like it!"
    return opening + "I can only help with the lights, heating, door, window and oven."

"""Speech to text with Whisper, on this computer. No sound is sent to the internet.

Run it once with internet to download the model (about 145 MB):

    .venv\\Scripts\\python speech.py

Two words that differ in one sound are a minimal pair: heat / seat, on / off. Whisper
can confuse them, above all in noise. There are two cases:
1. Only one of the two makes sense in a house. "Turn up the seat" is repaired.
2. Both make sense: "turn on" and "turn off". If Whisper was unsure, we ask.
"""
import re
from functools import lru_cache

from context import split
from grammar import parse
from rules import analyse

MODEL = "base.en"
SURE = 0.6  # below this probability, "on" or "off" is checked with the user
OPPOSITES = {"on": "off", "off": "on"}
# What Whisper may hear -> the word of our house that differs in one sound.
ONE_SOUND_AWAY = {
    "seat": "heat", "eat": "heat", "gold": "cold", "old": "cold", "not": "hot", "worn": "warm", "warn": "warm",
    "mouse": "house", "right": "light", "night": "light", "rights": "lights", "nights": "lights", "race": "raise",
    "shot": "shut", "short": "shut", "even": "oven", "clothes": "close", "widow": "window", "of": "off",
}


@lru_cache
def model():
    from faster_whisper import WhisperModel  # imported late: typing works without it
    return WhisperModel(MODEL, device="cpu", compute_type="int8")


def makes_sense(text):
    """Is this something one says to a house? The same rules as for typed sentences."""
    return any(parse(part) for part in split(text)) or analyse(text)["act"] in ("request", "question", "hint", "prohibition")


def repair(text):
    """Exchange one word for its neighbour if only that makes a sensible sentence."""
    if makes_sense(text):
        return text
    for match in re.finditer(r"[A-Za-z]+", text):
        neighbour = ONE_SOUND_AWAY.get(match[0].lower())
        # "We have an old kitchen" is a normal sentence. Only "in here" speaks of the temperature.
        if neighbour and (neighbour not in ("hot", "cold") or "in here" in text.lower()):
            neighbour = neighbour.capitalize() if match[0][0].isupper() else neighbour
            changed = text[:match.start()] + neighbour + text[match.end():]
            if makes_sense(changed):
                return changed
    return text


def transcribe(audio):
    """audio: a file, or a list of numbers sampled at 16 kHz.

    heard   the words Whisper wrote down
    text    the same after repair
    check   the sentence with on/off exchanged, if Whisper was unsure of that word.
            With two such words, only the least sure one is checked.
    """
    segments, _ = model().transcribe(audio, language="en", beam_size=5, word_timestamps=True, vad_filter=True)
    words = [word for segment in segments for word in segment.words]
    heard = "".join(word.word for word in words).strip()
    text, check = repair(heard), None
    # The repair may turn "of" into "off", so the two lists have the same length.
    sure = [word.probability for word in words if re.sub(r"\W", "", word.word.lower()) in ("on", "off", "of")]
    places = list(re.finditer(r"\b(?:on|off|of)\b", text, re.IGNORECASE))
    unsure = [(p, place) for p, place in zip(sure, places) if p < SURE and place[0].lower() in OPPOSITES]
    if unsure:
        place = min(unsure, key=lambda pair: pair[0])[1]
        check = text[:place.start()] + OPPOSITES[place[0].lower()] + text[place.end():]
    return {"heard": heard, "text": text, "check": check}


if __name__ == "__main__":
    model()
    print(f"The Whisper model {MODEL} is ready.")

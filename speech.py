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
        if neighbour:
            neighbour = neighbour.capitalize() if match[0][0].isupper() else neighbour
            changed = text[:match.start()] + neighbour + text[match.end():]
            if makes_sense(changed):
                return changed
    return text


def transcribe(audio):
    """audio: a file, or a list of numbers sampled at 16 kHz.

    heard   the words Whisper wrote down
    text    the same after repair
    check   the sentence with on/off exchanged, if Whisper was unsure of that word
    """
    segments, _ = model().transcribe(audio, language="en", beam_size=5, word_timestamps=True, vad_filter=True)
    words = [word for segment in segments for word in segment.words]
    heard = "".join(word.word for word in words).strip()
    text, check = repair(heard), None
    for word in words:
        key = re.sub(r"\W", "", word.word.lower())
        if key in OPPOSITES and word.probability < SURE:
            check = re.sub(rf"\b{key}\b", OPPOSITES[key], text, count=1, flags=re.IGNORECASE)
    return {"heard": heard, "text": text, "check": check}


if __name__ == "__main__":
    model()
    print(f"The Whisper model {MODEL} is ready.")

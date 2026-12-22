"""Builds training.csv from MASSIVE sentences and our AI-generated sentences.

Run once. It stops if training.csv exists, so it can never erase the group's
corrections. MASSIVE: FitzGerald et al., 2022, licence CC BY 4.0, read from the
Hugging Face copy "mteb/amazon_massive_intent" (English, training split).
"""
import csv
import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

HERE = Path(__file__).parent
OUTPUT = HERE / "training.csv"
COLUMNS = ["id", "text", "intent", "request_type", "sentiment", "source", "checked_by"]

# Broken sentences, or requests our house cannot carry out.
REMOVE = {
    "and the light began", "by switch off", "by remote sensor", "time constrain", "sandle",
    "switch off", "please turn off the kitchen", "control lights turn off room lights",
    "all lights has to be turned off during the day", "turn all lights off during the day",
    "during the daytime all lights has to be turned off",
    "lights off for the kids bedroom please then change the lights to my room to red",
    "you should know about", "please give me address of salman khan apartment",
}
# MASSIVE labels that we judged to be wrong.
CORRECT = {"lights out": "lights_off", "turn out the lights": "lights_off"}
# MASSIVE has few "on" sentences. Our lamps have no dimmer, so for these
# "brighter" sentences, switching the light on is the sensible action.
BRIGHTER_TO_KEEP = {
    "more light please", "i need more light", "i can't see let's make it brighter",
    "please make the room brighter", "it's a bit dark increase lighting", "turn out the lights",
}
HINTS = {
    "it's awfully dark here", "it's too dark i can't even see my hands", "it's dark in the living room",
    "it is dark", "i can't see anything", "i need more light", "time to sleep", "good night",
    "i want to sleep", "i don't need light", "i don't need the lights",
}
LIGHTS_OFF_LIMIT = 60  # MASSIVE has about 140: too many compared with the other intents

UNRELATED = ["weather_query", "alarm_set", "play_music", "calendar_set", "qa_factoid", "news_query",
             "cooking_recipe", "transport_query", "email_sendemail", "general_joke", "iot_coffee", "iot_cleaning"]
UNRELATED_PER_LABEL = 10
# Unrelated sentences with these words could really be about our house.
HOUSE_WORDS = re.compile(r"\b(lights?|lamps?|window|door|oven|thermostat|heat\w*|temperature|"
                         r"cold|hot|warm\w*|cool\w*|freezing|dark|bright)\b")


def fetch(label, offset=0):
    query = urlencode({"dataset": "mteb/amazon_massive_intent", "config": "en", "split": "train",
                       "where": f"\"label\"='{label}'", "offset": offset, "length": 100})
    for attempt in range(3):
        try:
            with urlopen(f"https://datasets-server.huggingface.co/filter?{query}", timeout=20) as reply:
                rows = json.load(reply)["rows"]
            break
        except OSError:
            if attempt == 2:
                raise
    # "olly" is the wake word of the original assistant, not part of the message.
    texts = (re.sub(r"\bolly\b", "", row["row"]["text"]) for row in rows)
    return list(dict.fromkeys(" ".join(text.split()) for text in texts))


def request_type(text):
    if text in HINTS:
        return "hint"
    if re.search(r"\b(can|could|will|would) you\b", text):
        return "conventional"
    return "direct"


def massive_rows(rng):
    jobs = [("iot_hue_lighton", 0), ("iot_hue_lightoff", 0), ("iot_hue_lightoff", 100), ("iot_hue_lightup", 0)]
    jobs += [(label, 0) for label in UNRELATED]
    with ThreadPoolExecutor(4) as pool:
        on, off_1, off_2, brighter, *unrelated = pool.map(lambda job: fetch(*job), jobs)

    intents = {text: "lights_on" for text in on + [t for t in brighter if t in BRIGHTER_TO_KEEP]}
    intents.update({text: "lights_off" for text in off_1 + off_2})
    intents.update({text: label for text, label in CORRECT.items() if text in intents})
    intents = {text: label for text, label in intents.items() if text not in REMOVE}

    off = [text for text, label in intents.items() if label == "lights_off"]
    must_keep = [text for text in off if text in HINTS or text in CORRECT]
    others = [text for text in off if text not in must_keep]
    kept_off = set(must_keep + rng.sample(others, LIGHTS_OFF_LIMIT - len(must_keep)))

    for text, label in intents.items():
        if label == "lights_on" or text in kept_off:
            yield text, label, request_type(text), "neutral", "massive"
    for texts in unrelated:
        usable = [text for text in texts if text not in REMOVE and not HOUSE_WORDS.search(text)]
        for text in rng.sample(usable, min(UNRELATED_PER_LABEL, len(usable))):
            yield text, "unrelated", "", "neutral", "massive"


def generated_rows():
    header = None
    for line in (HERE / "generated_original.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            header = [part.strip().replace("-", "") for part in line.strip("[]").split("|")]
        else:
            yield (line, *header, "generated")


def main():
    if OUTPUT.exists():
        raise SystemExit("training.csv already exists. Stopping, so your corrections are not erased.")
    rng = random.Random(42)  # fixed, so the same sentences are chosen every time
    rows, seen = [], set()
    for row in [*massive_rows(rng), *generated_rows()]:
        key = re.sub(r"[^a-z0-9' ]", "", row[0].lower())
        if key not in seen:
            seen.add(key)
            rows.append(row)
    rows.sort(key=lambda row: row[1])  # same intents together: easier to check
    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        writer.writerows([number, *row, ""] for number, row in enumerate(rows, 1))
    print(f"Wrote {len(rows)} sentences to {OUTPUT.name}")


if __name__ == "__main__":
    main()

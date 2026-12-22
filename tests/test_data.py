"""Checks the data files. Run after every correction."""
import csv
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
ACTIONS = {"lights_on", "lights_off", "window_open", "window_close", "door_open", "door_close",
           "oven_on", "oven_off", "heat_up", "heat_down"}
INTENTS = ACTIONS | {"ask_state", "report_problem", "forbid", "praise", "unrelated"}
SENTIMENTS = {"positive", "neutral", "negative"}
CHALLENGES = {"", "indirect", "keyword_trap", "negation", "contrast", "irony", "idiom", "typo"}


def read(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def simplify(text):
    return " ".join(re.sub(r"[^a-z0-9' ]", " ", text.lower().replace("’", "'")).split())


def check_labels(name):
    for row in read(name):
        where = f"{name}, id {row['id']}: {row['text']}"
        assert row["text"].strip(), where
        assert row["intent"] in INTENTS, where
        assert row["sentiment"] in SENTIMENTS, where
        assert row["source"] in {"massive", "generated"}, where
        allowed = {"direct", "conventional", "hint"} if row["intent"] in ACTIONS else {""}
        assert row["request_type"] in allowed, where


def test_training_labels_are_valid():
    check_labels("training.csv")


def test_test_labels_are_valid():
    check_labels("test.csv")
    for row in read("test.csv"):
        assert row["challenge"] in CHALLENGES, f"id {row['id']}: {row['text']}"


def test_training_has_no_repeated_sentences():
    counts = Counter(simplify(row["text"]) for row in read("training.csv"))
    assert [text for text, count in counts.items() if count > 1] == []


def test_every_intent_has_enough_examples():
    counts = Counter(row["intent"] for row in read("training.csv"))
    assert {intent: counts[intent] for intent in INTENTS if counts[intent] < 15} == {}


def test_test_set_covers_every_intent_and_sentiment():
    rows = read("test.csv")
    intents = Counter(row["intent"] for row in rows)
    sentiments = Counter(row["sentiment"] for row in rows)
    assert {intent: intents[intent] for intent in INTENTS if intents[intent] < 8} == {}
    assert min(sentiments[sentiment] for sentiment in SENTIMENTS) >= 20


def test_no_test_sentence_is_also_in_training():
    """If this fails, delete the listed sentences from training.csv, not from the test."""
    training = {simplify(row["text"]) for row in read("training.csv")}
    testing = {simplify(row["text"]) for row in read("test.csv")}
    assert training & testing == set()

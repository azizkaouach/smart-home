import pytest

from rules import analyse


@pytest.mark.parametrize("text, act, intent", [
    ("Can you open the window?", "request", "window_open"),
    ("Is the window open?", "question", "ask_state"),
    ("The window won't open!", "problem", "report_problem"),
    ("Don't open the window", "prohibition", "forbid"),
    ("Do not open the door.", "prohibition", "forbid"),
    ("Keep the door shut.", "prohibition", "forbid"),
    ("Why don't you open the window?", "request", "window_open"),
    ("Don't forget to close the window", "request", "window_close"),
    ("Do you mind closing the door?", "request", "door_close"),
    ("the oven made the room so hott!!!", "hint", "heat_down"),
    ("This room is too cold", "hint", "heat_up"),
    ("It's not cold in here", "hint", "heat_down"),
    ("It isn't cold in here", "hint", "heat_down"),
    ("It's not hot in here", "hint", "heat_up"),
    ("The room is not warm enough", "hint", "heat_up"),
    ("It's not too cold in here", "hint", "forbid"),
    ("I'm so cold I can't sleep", "hint", "heat_up"),
    ("The door opened by itself", "problem", "report_problem"),
    ("The lights went off", "problem", "report_problem"),
    ("It's too hot, open the window", "request", "window_open"),
    ("Would you mind closing the door?", "request", "door_close"),
    ("Please make sure the oven is off", "request", "oven_off"),
    ("Can you warm this place up?", "request", "heat_up"),
    ("Don't open the window, close the door", "request", "door_close"),
    ("Do you know whether the oven is off?", "question", "ask_state"),
    ("Kitchen light off, please", "request", "lights_off"),
])
def test_dialogue_acts(text, act, intent):
    result = analyse(text)
    assert (result["act"], result["intent"]) == (act, intent)


@pytest.mark.parametrize("text, sentiment", [
    ("It's good", "positive"),
    ("It's not good", "negative"),
    ("Not bad at all", "positive"),
    ("I couldn't be happier", "positive"),
    ("The light is nice, but the oven is terrible", "negative"),
    ("The oven is terrible, but the light is nice", "positive"),
    ("Oh great, the lights are off again.", "negative"),
    ("It looks like rain", None),
    ("What is the best recipe for tacos?", None),
])
def test_sentiment(text, sentiment):
    assert analyse(text)["sentiment"] == sentiment


@pytest.mark.parametrize("text", ["", "!!!", "tell me a joke", "is it cold outside", "it is hot outside", "the pizza is too cold"])
def test_no_rule_applies(text):
    assert analyse(text)["intent"] is None

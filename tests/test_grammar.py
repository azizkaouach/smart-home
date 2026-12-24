import pytest

from context import Memory, readings
from grammar import parse


def read(text, memory=None):
    """The readings, written as short strings that are easy to compare."""
    found, _ = readings(text, memory or Memory())
    short = [", ".join(" ".join(str(x) for x in (a["action"], a["room"], a["device"], a["minutes"]) if x) for a in actions)
             for actions in found]
    return sorted(set(short))


@pytest.mark.parametrize("text, expected", [
    ("Close the window and open the door", ["close window, open door"]),
    ("Turn off the oven and the lights", ["off oven, off lights"]),
    ("Turn the oven off and the lights on", ["off oven, on lights"]),
    ("Close the window, turn off the oven and turn on the kitchen light", ["close window, off oven, on kitchen lights"]),
    ("Turn off all the lights except the kitchen", ["off living room lights"]),
    ("Turn everything off except the oven", ["off living room lights, off kitchen lights"]),
    ("Would you mind closing the window?", ["close window"]),
    ("Turn off all the lights and the oven but not the kitchen light", ["off living room lights, off oven"]),
    ("Turn the lights on in the kitchen", ["on kitchen lights"]),
    ("Turn on the lights in both rooms", ["on lights"]),
    ("Switch the oven off and in half an hour turn off the lights", ["off oven, off lights 30"]),
    ("Turn off the lights 10 minutes from now", ["off lights 10"]),
    ("Make sure the window and the door are closed", ["close window, close door"]),
    ("Could you turn the oven off when you get a chance?", ["off oven"]),
    # A comma before the time separates it from "the lights".
    ("Turn off the oven and the lights, in ten minutes", ["off oven 10, off lights 10"]),
    ("It's cold, so make it warmer and close the window", ["up thermostat, close window"]),
])
def test_one_reading(text, expected):
    assert read(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Turn off the oven and the lights in ten minutes", ["off oven 10, off lights 10", "off oven, off lights 10"]),
    ("Close the window and open the door in 5 mins", ["close window 5, open door 5", "close window, open door 5"]),
    ("Turn off the lights and the oven in the kitchen", ["off kitchen lights, off oven", "off lights, off oven"]),
])
def test_attachment_ambiguity(text, expected):
    assert read(text) == expected


@pytest.mark.parametrize("text, expected", [
    # The position of the particle or of the time phrase leaves only one reading.
    ("Turn the oven and the lights off in ten minutes", ["off oven 10, off lights 10"]),
    ("In ten minutes, turn off the oven and the lights", ["off oven 10, off lights 10"]),
    ("Turn off the oven now and the lights in twenty-five minutes", ["off oven, off lights 25"]),
    # There is no oven in the living room.
    ("Turn off the oven and the lights in the living room", ["off oven, off living room lights"]),
])
def test_word_order_or_the_house_removes_the_ambiguity(text, expected):
    assert read(text) == expected


@pytest.mark.parametrize("text", [
    "The door is open", "the door closed", "Don't open the window", "Is the window open?",
    "I turned off the oven", "It's cold in here", "hello", "",
])
def test_only_commands_have_a_tree(text):
    assert parse(text) == []

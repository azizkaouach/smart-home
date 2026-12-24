import pytest

from context import Memory
from test_grammar import read


def after(*messages):
    memory = Memory()
    for message in messages:
        memory.remember(message, [])
    return memory


@pytest.mark.parametrize("said, text, expected", [
    (["Is the oven on?"], "Turn it off", ["off oven"]),
    # The most recent device that fits: an oven cannot be closed.
    (["The door is open", "Is the oven on?"], "Close it", ["close door"]),
    (["Is the oven on?", "The kitchen light is flickering"], "Turn it off", ["off kitchen lights"]),
    # Two devices fit and were named together.
    (["Are the window and the door open?"], "Close it", ["close door", "close window"]),
    (["Are the window and the door open?"], "Close them", ["close window, close door"]),
    (["The oven is hot and the lights are on"], "Turn them off", ["off oven, off lights"]),
    # Number: "it" prefers the single device, "them" the plural one.
    (["Is the oven on?", "The lights are bright"], "Turn it off", ["off oven"]),
    (["The lights are on", "Is the oven on?"], "Turn them off", ["off lights"]),
    (["The lights are on"], "Turn it off", ["off lights"]),
    (["The lights keep turning off by themselves"], "Turn them both on", ["on lights"]),
])
def test_reference_to_an_earlier_message(said, text, expected):
    assert read(text, after(*said)) == expected


@pytest.mark.parametrize("text, expected", [
    ("Open the door and close it", ["open door, close door"]),
    ("The oven is still on. Turn it off", ["off oven"]),
    ("The door is open, close it", ["close door"]),
    ("Turn it up", ["up thermostat"]),  # only the heating goes up
    ("Turn it on", []),                 # the oven or the lights?
])
def test_reference_inside_a_message(text, expected):
    assert read(text) == expected


def test_only_three_messages_are_remembered():
    assert read("Turn it off", after("Is the oven on?", "hello", "hello")) == ["off oven"]
    assert read("Turn it off", after("Is the oven on?", "hello", "hello", "hello")) == []


def test_a_device_that_was_only_changed_is_remembered():
    memory = Memory()
    memory.remember("It's stuffy in here", [{"device": "window", "action": "open", "room": None, "minutes": 0}])
    assert read("Close it", memory) == ["close window"]

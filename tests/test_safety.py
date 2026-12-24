"""The house must not do something nobody asked for.

The sentences were found by a reviewer who tried to break the assistant. None of them
comes from the test files.
"""
import json
import time

import pytest

from app import create_app
from grammar import draw, parse


@pytest.fixture
def talk():
    client = create_app().test_client()

    def say(text, **options):
        return client.post("/api/command", json={"text": text, **options}).get_json()
    say.client = client
    return say


FRESH = {"lights": {"living room": "on", "kitchen": "on"}, "thermostat": 20, "window": "closed", "door": "closed",
         "oven": "off", "waiting": []}


@pytest.mark.parametrize("answer", [
    "Don't open the door", "Is the door open?", "Why is the door closed?", "Not the window", "The window is broken!",
    "I hate the door", "One of the lights flickers", "Two lights are broken", "not 1", "One moment, who is there?",
])
def test_only_an_answer_answers_a_question(talk, answer):
    talk("Are the window and the door closed?")
    assert len(talk("Open it")["reasoning"]["options"]) == 2
    assert talk(answer)["state"] == FRESH


@pytest.mark.parametrize("answer", ["no, the second one", "I mean the second one", "2 please", "option two", "The door, please"])
def test_other_ways_to_answer(talk, answer):
    talk("Are the window and the door closed?")
    talk("Open it")
    assert talk(answer)["state"] == {**FRESH, "door": "open"}


@pytest.mark.parametrize("sentence", [
    "I opened the window", "She opened the door", "My brother turned the oven on", "Someone left the oven on",
    "Who opened the door?", "Nobody should open the door", "Avoid opening the door", "You needn't open the door",
    "There is no reason to open the door", "The kitchen light is off", "Make sure the door is not open",
    "Close the door and don't open the window", "Close the window and don't open the door",
    "Don‘t open the door", "Don´t open the door", "Donʼt open the door", "Don`t open the door", "donot open the door",
])
def test_nothing_is_opened_or_switched_on(talk, sentence):
    assert talk(sentence)["state"] == FRESH


def test_a_negated_make_sure_asks_for_the_opposite(talk):
    talk("Open the door")
    assert talk("Make sure the door is not open")["state"] == FRESH


@pytest.mark.parametrize("sentence, living_room, kitchen", [
    ("Turn off the lights except in the kitchen", "off", "on"),
    ("Turn off the lights in the house except the kitchen light", "off", "on"),
    ("Turn off the kitchen light and don't touch the living room light", "on", "off"),
])
def test_the_right_room(talk, sentence, living_room, kitchen):
    assert talk(sentence)["state"]["lights"] == {"living room": living_room, "kitchen": kitchen}


@pytest.mark.parametrize("sentence, minutes", [
    ("Turn on the oven in 200 minutes", 200), ("Turn on the oven in two hours", 120),
    ("Turn on the oven in an hour and a half", 90), ("Turn on the oven in one hour", 60),
])
def test_long_times(talk, sentence, minutes):
    state = talk(sentence)["state"]
    assert state["oven"] == "off" and state["waiting"] == [{"minutes": minutes, "text": "turn on the oven"}]


@pytest.mark.parametrize("sentence, answer", [
    ("Turn on the oven in 90 seconds", "times"), ("Turn on the oven in 1.5 minutes", "times"),
    ("Turn on the oven in -5 minutes", "times"), ("Turn on the oven at six", "times"),
    ("Turn on the oven for 20 minutes, then turn it off", "times"), ("Turn on the oven later", "times"),
    ("Turn off the lights in the bedroom", "no bedroom"), ("Turn on the lights in the garage", "no garage"),
    ("Turn on the oven light", "oven light"), ("Open the oven door", "oven door"),
    ("Open the window or the door", "not sure"), ("Turn off the oven in the living room", "no oven in the living room"),
])
def test_the_house_says_what_it_did_not_understand(talk, sentence, answer):
    data = talk(sentence)
    assert data["state"] == FRESH and answer in data["reply"]


@pytest.mark.parametrize("sentence", ["Turn on the oven and the fan", "Turn on the oven and close the garage"])
def test_the_rest_of_a_sentence_is_not_dropped_silently(talk, sentence):
    data = talk(sentence)
    assert data["state"]["oven"] == "on" and "rest" in data["reply"]


def test_a_waiting_action_can_be_cancelled(talk):
    for cancel in ("Don't turn off the oven", "Cancel that", "Leave the oven on", "Never mind"):
        talk("Turn on the oven")
        assert talk("Turn off the oven in 10 minutes")["state"]["waiting"]
        data = talk(cancel)
        assert data["state"]["waiting"] == [] and data["reply"] == "Okay, I won't turn off the oven."
    talk("Turn off the oven in 10 minutes")
    assert talk("Don't open the window")["state"]["waiting"]
    assert talk("Don't turn on the oven")["state"]["waiting"]


def test_cancel_with_nothing_to_cancel(talk):
    assert talk("Cancel that")["reply"] == "Okay, I won't change anything."


def test_them_can_be_named_in_two_messages(talk):
    talk("Is the window open?")
    talk("Is the door open?")
    state = talk("Open them")["state"]
    assert (state["window"], state["door"]) == ("open", "open")


def test_many_ambiguous_words_do_not_block_the_house(talk):
    started = time.time()
    data = talk("are the window and the door closed. " + "open it. " * 18)
    assert time.time() - started < 5 and data["state"] == FRESH


def test_strange_characters_and_a_full_disk(talk, monkeypatch):
    assert talk("I hate this house \ud83d")["reasoning"]["sentiment"] == "negative"
    assert talk.client.get("/api/feedback").status_code == 200

    def full(*args):
        raise OSError("disk full")
    monkeypatch.setattr("feedback.Feedback.add", full)
    assert talk("I hate the oven")["reply"]


# ---------- the syntax trees on the page ----------
def nodes(tree):
    yield tree
    for child in tree[1:]:
        if isinstance(child, list):
            yield from nodes(child)


@pytest.mark.parametrize("sentence", [
    "In ten minutes, turn off the lights", "Turn off the oven and the lights, in ten minutes",
    "Turn off the lights in the house", "Close the window, then open the door", "Turn off the oven now",
])
def test_each_node_holds_one_word_or_only_nodes(sentence):
    for tree in parse(sentence):
        for node in nodes(json.loads(json.dumps(draw(tree)))):
            assert len(node) == 2 or all(isinstance(child, list) for child in node[1:])


def test_labels():
    def labels(sentence):
        return [node for node in nodes(draw(parse(sentence)[0])) if isinstance(node[1], str)]
    assert ["Adv", "now"] in labels("Turn off the oven now")
    assert ["Adv", "then"] in labels("Close the window, then open the door")
    assert ["Punct", ","] in labels("Close the window, then open the door")
    assert ["Pron", "everything"] in labels("Turn off everything")


# ---------- second round of the review ----------
@pytest.mark.parametrize("sentence", [
    "Don't worry", "I'm not hungry", "I don't like this song", "Don't you like pizza?", "Not bad!", "I'm not sure",
    "Don't forget", "Leave me alone", "Don't open the window", "Don't turn on the lights", "Keep the lights off",
])
def test_other_sentences_do_not_cancel(talk, sentence):
    talk("Turn off the lights in 10 minutes")
    assert talk(sentence)["state"]["waiting"] == [{"minutes": 10, "text": "turn off the lights"}]


@pytest.mark.parametrize("before, sentence, waiting", [
    ("Turn off the kitchen light in 10 minutes", "Don't turn off the living room light", ["turn off the kitchen light"]),
    ("Turn off the lights in 10 minutes", "Don't turn off the kitchen light", ["turn off the living room light"]),
    ("Turn on the oven in 10 minutes", "Keep the oven on", ["turn on the oven"]),
    ("Close the door in 10 minutes", "Leave the door closed", ["close the door"]),
    ("Close the door in 10 minutes", "Leave the door open", []),
    ("Turn off the oven in 10 minutes. Turn off the lights in 10 minutes", "Don't turn them off", ["turn off the oven"]),
    ("Turn off the oven in 10 minutes. Turn off the lights in 10 minutes", "Cancel the oven", ["turn off the lights"]),
    ("Turn off the oven in 10 minutes", "Don't do that", []),
])
def test_only_what_was_meant_is_cancelled(talk, before, sentence, waiting):
    assert talk(before)["state"]["waiting"]
    assert [later["text"] for later in talk(sentence)["state"]["waiting"]] == waiting


@pytest.mark.parametrize("sentence, change", [
    ("Never mind the window, open the door", {"door": "open"}),
    ("Forget it, turn on the oven", {"oven": "on"}),
    ("Never mind, just turn on the oven", {"oven": "on"}),
    ("Cancel that and open the window", {"window": "open"}),
])
def test_a_command_after_never_mind(talk, sentence, change):
    talk("Turn off the lights in 10 minutes")
    state = talk(sentence)["state"]
    assert {**state, "waiting": []} == {**FRESH, **change}
    assert not state["waiting"] or "window, open" in sentence


@pytest.mark.parametrize("start, sentence, change", [
    ("Open the window", "Close the door and leave the window open", {"window": "open"}),
    ("Open the door", "Close the window and keep the door open", {"door": "open"}),
    ("", "Close the window and open the curtains", {}), ("", "Turn on the lights and turn off the TV", {}),
    ("", "Turn on the lights and leave the oven off", {}), ("", "Turn on the oven and turn off the radio", {"oven": "on"}),
    ("", "I'd like you to open the door", {"door": "open"}), ("", "I would like you to open the door", {"door": "open"}),
    ("", "Turn off the kitchen light but not the living room light", {"lights": {"living room": "on", "kitchen": "off"}}),
    ("", "Turn on the oven at 180 degrees", {"oven": "on"}), ("", "Open the door to the garden", {"door": "open"}),
    ("", "Turn on the oven in a minute", {"waiting": [{"minutes": 1, "text": "turn on the oven"}]}),
])
def test_exactly_this_changes(talk, start, sentence, change):
    if start:
        talk(start)
    assert talk(sentence)["state"] == {**FRESH, **change}


def test_no_needless_complaint(talk):
    assert talk("Open the window and thank you")["reply"] == "The window is open."
    assert talk("Let some fresh air in")["reply"] == "The window is open."


def test_locking_is_not_opening(talk):
    talk("Open the door")
    assert talk("Lock the door")["state"] == FRESH


@pytest.mark.parametrize("sentence", [
    "At six, turn on the oven", "Tomorrow, turn on the oven", "In 90 seconds, turn on the oven",
    "If I say pizza, turn on the oven", "Turn on the oven, but not now", "When I leave, turn off the lights",
])
def test_a_time_in_front_counts_too(talk, sentence):
    data = talk(sentence)
    assert data["state"] == FRESH and "times" in data["reply"]


@pytest.mark.parametrize("sentence", [
    "Mum turned on the oven", "Aziz opened the door", "Yesterday I turned off the lights", "I always turn off the lights",
    "It is forbidden to turn on the oven", "Nobody is allowed to open the window",
])
def test_more_statements_and_prohibitions(talk, sentence):
    assert talk(sentence)["state"] == FRESH


@pytest.mark.parametrize("answer, window, door", [
    ("I have two doors", "closed", "closed"),
    ("The door, not the window", "closed", "open"), ("No, the window", "open", "closed"), ("Both", "open", "open"),
])
def test_more_answers(talk, answer, window, door):
    talk("Are the window and the door closed?")
    talk("Open it")
    state = talk(answer)["state"]
    assert (state["window"], state["door"]) == (window, door)


def test_a_sentence_about_a_device_is_not_an_answer(talk):
    talk("Are the window and the door closed?")
    talk("Open it")
    assert talk("My door squeaks")["reasoning"]["act"] != "answer"

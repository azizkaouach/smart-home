from evaluate_dialogues import agreement, last_device, run, start_house, step_3, timeline, parse_states
from assistant import understand


def row(sentence, expected, before="", start=""):
    return {"id": "X", "sentence": sentence, "expected": expected, "said_before": before, "start": start}


def test_states_are_read_like_the_design_says():
    assert parse_states("lights=off in 10; oven = on") == [
        ("living room light", "off", 10), ("kitchen light", "off", 10), ("oven", "on", 0)]
    assert start_house("thermostat=24; kitchen light=off").state()["thermostat"] == 24


def test_a_correct_answer_has_the_right_changes_and_no_others():
    assert run(understand, row("Turn off the oven and the lights", "oven=off; lights=off", start="oven=on")) == ("act", True)
    assert run(understand, row("Turn off the oven and the lights", "lights=off", start="oven=on")) == ("act", False)
    assert run(understand, row("Turn off the lights in 5 minutes", "lights=off in 5")) == ("act", True)
    assert run(understand, row("Turn off the lights in 5 minutes", "lights=off")) == ("act", False)
    assert run(understand, row("Turn it on", "ask")) == ("ask", True)
    assert run(understand, row("Is the oven on?", "nothing")) == ("nothing", True)
    assert run(understand, row("Close the window", "window=closed")) == ("nothing", True)  # already closed


def test_the_simple_systems_make_the_mistakes_we_expect():
    assert not run(step_3, row("Turn it on", "oven=on", before="Is the oven on?"))[1]
    assert run(last_device, row("Turn it on", "oven=on", before="Is the oven on?"))[1]
    # The last device is an oven, which cannot be closed.
    assert not run(last_device, row("Close it", "door=closed", before="Is the door open? | Is the oven on?", start="door=open"))[1]


def test_two_readers_agree_when_the_house_ends_up_the_same():
    first = [row("Close the window", "window=closed"), {**row("Open it", "ask"), "id": "Y"}]
    assert agreement(first, [{"id": "X", "expected": "nothing"}, {"id": "Y", "expected": "door=open"}]) == ["Y"]


def test_what_was_already_waiting_belongs_to_the_house():
    before = "Turn off the lights in ten minutes"
    assert run(understand, row("Turn on the oven", "oven=on", before=before)) == ("act", True)
    assert run(understand, row("Is the oven on?", "nothing", before=before)) == ("nothing", True)


def test_refusing_cancelling_and_heating_are_scored():
    assert run(understand, row("Open the window or the door", "ask")) == ("ask", True)
    before = "Turn off the lights in ten minutes"
    assert run(understand, row("Turn on the oven", "oven=on", before=before + " | Cancel that")) == ("act", True)
    assert run(understand, row("Cancel that", "cancel", before=before)) == ("act", True)
    assert run(understand, row("Turn up the heating", "thermostat=22", before="Turn up the heating in ten minutes")) == ("act", True)

import pytest

from app import create_app
from assistant import interpret, reply_for
from classifier import normalize
from house import House


def ask(text):
    result = interpret(text)
    return result, reply_for(result, House().state())


def test_normalize_removes_capitals_and_punctuation():
    assert normalize("Don’t open  the window!") == normalize("don't open the window") == "dont open the window"


# The examples the guidelines require.
@pytest.mark.parametrize("text, device, action", [
    ("It's freezing in here", "thermostat", "up"),
    ("Can you open the window?", "window", "open"),
])
def test_required_actions(text, device, action):
    result, _ = ask(text)
    assert (result["device"], result["action"]) == (device, action)


def test_required_complaint_is_acknowledged_with_a_question():
    result, reply = ask("The lights keep turning off by themselves. This is annoying")
    assert result["sentiment"] == "negative"
    assert result["device"] is None
    assert "sorry" in reply and reply.endswith("?")


def test_same_words_different_meanings():
    assert ask("Don't open the window")[0]["device"] is None
    assert ask("Is the window open?")[1] == "The window is closed."
    assert ask("The window won't open!")[0]["intent"] == "report_problem"


def test_nonsense_does_nothing():
    assert ask("xyzzy")[0]["device"] is None


def test_the_house_asks_when_it_is_unsure(monkeypatch):
    monkeypatch.setattr("assistant.classify", lambda text: ("window_open", 0.2, "neutral"))
    result, reply = ask("anything")
    assert result["sure"] is False and result["device"] is None
    assert reply.endswith("?")


def test_the_switch_turns_the_rules_off():
    client = create_app().test_client()
    sentence = {"text": "Keep the door shut and never open the door"}
    on = client.post("/api/command", json=sentence).get_json()["reasoning"]
    off = client.post("/api/command", json={**sentence, "linguistics": False}).get_json()["reasoning"]
    assert on["intent"] == "forbid" and on["reasons"]
    assert off["intent"] == off["guess"] and off["reasons"] == []


def test_a_prohibition_does_not_change_the_house():
    client = create_app().test_client()
    before = client.get("/api/state").get_json()
    assert client.post("/api/command", json={"text": "Don't open the window"}).get_json()["state"] == before

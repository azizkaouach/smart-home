import pytest

import speech
from app import create_app


@pytest.mark.parametrize("heard, meant", [
    ("Turn up the seat.", "Turn up the heat."),
    ("Is the right on?", "Is the light on?"),
    ("It's gold in here.", "It's cold in here."),
    ("Shot the window.", "Shut the window."),
    ("Turn of the lights.", "Turn off the lights."),
])
def test_a_word_that_makes_no_sense_is_repaired(heard, meant):
    assert speech.repair(heard) == meant


@pytest.mark.parametrize("heard", [
    "Turn on the oven.", "It's not cold in here.", "Turn off the light on the right.", "I like old mouse stories.",
    "Good night.", "", "We have an old kitchen", "I am not here", "It's not here",
])
def test_other_sentences_stay_as_they_are(heard):
    assert speech.repair(heard) == heard


class FakeModel:
    """Stands in for Whisper: returns fixed words with a probability."""
    def __init__(self, *words):
        self.words = words

    def transcribe(self, audio, **options):
        word = type("Word", (), {})
        words = []
        for text, probability in self.words:
            one = word()
            one.word, one.probability = text, probability
            words.append(one)
        return [type("Segment", (), {"words": words})()], None


def test_an_unsure_on_or_off_is_checked(monkeypatch):
    unsure = FakeModel((" Turn", .9), (" off", .4), (" the", .9), (" oven.", .9))
    monkeypatch.setattr(speech, "model", lambda: unsure)
    assert speech.transcribe(b"") == {"heard": "Turn off the oven.", "text": "Turn off the oven.", "check": "Turn on the oven."}


def test_the_least_sure_word_is_checked(monkeypatch):
    def check(*words):
        monkeypatch.setattr(speech, "model", lambda: FakeModel(*words))
        return speech.transcribe(b"")["check"]
    assert check((" Turn", .9), (" of", .3), (" the", .9), (" oven.", .9)) == "Turn on the oven."
    assert check((" Turn", .9), (" on", .9), (" the", .9), (" oven", .9), (" and", .9), (" turn", .9), (" on", .3),
                 (" the", .9), (" lights.", .9)) == "Turn on the oven and turn off the lights."


def test_the_page_can_send_sound(monkeypatch):
    monkeypatch.setattr(speech, "model", lambda: FakeModel((" Open", .9), (" the", .9), (" window.", .9)))
    client = create_app().test_client()
    assert client.post("/api/speech", data=b"sound").get_json()["text"] == "Open the window."
    assert client.post("/api/speech", data=b"").status_code == 400


def test_broken_sound_gives_a_clear_message(monkeypatch):
    def broken():
        raise ValueError("not a sound")
    monkeypatch.setattr(speech, "model", broken)
    answer = create_app().test_client().post("/api/speech", data=b"not a sound")
    assert answer.status_code == 503 and "microphone" in answer.get_json()["error"]


def test_a_recording_is_saved_under_a_safe_name(tmp_path, monkeypatch):
    monkeypatch.setattr("app.RECORDINGS", tmp_path)
    client = create_app().test_client()
    assert client.post("/api/recording?speaker=LS&id=P1a", data=b"sound").status_code == 200
    assert (tmp_path / "LS" / "P1a.webm").read_bytes() == b"sound"
    assert client.post("/api/recording?speaker=../x&id=P1a", data=b"sound").status_code == 400
    assert client.post("/api/recording?speaker=LS&id=P99z", data=b"sound").status_code == 400

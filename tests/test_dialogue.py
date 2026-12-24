"""Whole conversations, through the web server."""
import pytest

from app import create_app


@pytest.fixture
def talk():
    client = create_app().test_client()

    def say(text, **options):
        return client.post("/api/command", json={"text": text, **options}).get_json()
    say.client = client
    return say


def test_two_actions_in_one_sentence(talk):
    data = talk("Close the window and open the door")
    assert (data["state"]["window"], data["state"]["door"]) == ("closed", "open")


def test_it_asks_when_the_readings_differ(talk):
    talk("Turn on the oven")
    data = talk("Turn off the oven and the lights in ten minutes")
    assert len(data["reasoning"]["options"]) == 2 and data["state"]["oven"] == "on"
    assert len(data["reasoning"]["trees"]) == 2
    data = talk("the second one")
    assert data["state"]["oven"] == "off"
    assert data["state"]["waiting"] == [{"minutes": 10, "text": "turn off the lights"}]


def test_it_acts_when_the_readings_have_the_same_result(talk):
    data = talk("Turn off the oven and the lights in ten minutes")  # the oven is already off
    assert data["reasoning"]["options"] == [] and len(data["reasoning"]["trees"]) == 2


@pytest.mark.parametrize("answer, window, door", [
    ("1", "open", "closed"), ("the second", "closed", "open"), ("the door", "closed", "open"),
    ("never mind", "closed", "closed"), ("Is the oven on?", "closed", "closed"),
])
def test_answers_to_a_question(talk, answer, window, door):
    talk("Are the window and the door closed?")
    assert len(talk("Open it")["reasoning"]["options"]) == 2
    state = talk(answer)["state"]
    assert (state["window"], state["door"]) == (window, door)


def test_unknown_it_is_a_question_and_not_a_guess(talk):
    before = talk.client.get("/api/state").get_json()
    data = talk("Turn it off")
    assert data["reply"] == "What should I turn off?" and data["state"] == before


def test_the_answer_to_a_complaint_is_understood(talk):
    talk("Turn off the lights")
    talk("The lights keep turning off by themselves. This is annoying")
    assert talk("turn them on")["state"]["lights"] == {"kitchen": "on", "living room": "on"}


def test_on_then_off_later_is_one_plan(talk):
    data = talk("Turn the oven on, then turn it off in 20 minutes")
    assert data["state"]["oven"] == "on" and data["state"]["waiting"][0]["minutes"] == 20
    talk.client.post("/api/wait")
    assert talk.client.post("/api/wait").get_json()["state"]["oven"] == "off"


def test_the_context_is_off_when_the_rules_are_off(talk):
    talk("Is the oven on?", linguistics=False)
    data = talk("Close the window and open the door", linguistics=False)
    assert data["reasoning"]["trees"] == [] and len(data["reasoning"]["actions"]) <= 1


def test_a_plain_command_shows_no_feeling(talk):
    talk("Open the window")
    assert "sorry" not in talk("Close it again")["reply"]


def test_questions_about_two_devices(talk):
    assert talk("Are the window and the door closed?")["reply"] == "The window is closed and the door is closed."


def test_feedback_is_grouped_and_neutral_is_left_out(talk):
    talk("The lights keep turning off by themselves. This is annoying")
    talk("The oven works brilliantly", spoken=True)
    talk("Open the window")
    stored = talk.client.get("/api/feedback").get_json()
    assert [entry["device"] for entry in stored["negative"]] == ["lights"]
    assert [entry["spoken"] for entry in stored["positive"]] == [True]
    assert talk.client.delete("/api/feedback").get_json() == {"negative": [], "positive": []}


def test_reset_gives_a_fresh_house_and_forgets(talk):
    talk("Open the window")
    talk.client.post("/api/reset")
    assert talk.client.get("/api/state").get_json()["window"] == "closed"
    assert talk("Close it")["reply"] == "What should I close?"


def test_it_in_a_question(talk):
    talk("Turn on the oven")
    assert talk("Is it on?")["reply"] == "The oven is on."
    assert talk("Turn it off then")["state"]["oven"] == "off"

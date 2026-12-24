import pytest

from app import create_app
from house import House
from keyword_baseline import interpret


def test_window_opens_and_closes():
    house = House()
    house.apply("window", "open")
    assert house.state()["window"] == "open"
    house.apply("window", "close")
    assert house.state()["window"] == "closed"


def test_thermostat_moves_two_degrees_and_stops_at_limits():
    house = House()
    start = house.state()["thermostat"]
    house.apply("thermostat", "up")
    assert house.state()["thermostat"] == start + 2
    for _ in range(20):
        house.apply("thermostat", "up")
    assert house.state()["thermostat"] == 30


def test_one_room_or_all_lights():
    house = House()
    house.apply("lights", "off")
    house.apply("lights", "on", room="kitchen")
    assert house.state()["lights"] == {"living room": "off", "kitchen": "on"}


@pytest.mark.parametrize("device, action, room", [
    ("window", "explode", None),
    ("toaster", "on", None),
    ("lights", "on", "garage"),
])
def test_impossible_actions_are_rejected(device, action, room):
    with pytest.raises(ValueError):
        House().apply(device, action, room)


@pytest.mark.parametrize("text, device, action", [
    ("It's too hot, open the window", "window", "open"),
    ("Can you open the window?", "window", "open"),
    ("It's freezing in here", "thermostat", "up"),
    ("It's too hot", "thermostat", "down"),
    ("Turn off the oven", "oven", "off"),
    ("close the door please", "door", "close"),
])
def test_baseline_understands_simple_commands(text, device, action):
    result = interpret(text)
    assert (result["device"], result["action"]) == (device, action)


def test_baseline_finds_the_room():
    assert interpret("turn on the kitchen light")["room"] == "kitchen"


def test_baseline_admits_when_it_does_not_understand():
    assert interpret("tell me a story")["device"] is None


def test_command_endpoint_changes_the_house():
    client = create_app().test_client()
    data = client.post("/api/command", json={"text": "It's too hot, open the window"}).get_json()
    assert data["state"]["window"] == "open"
    assert client.get("/api/state").get_json()["window"] == "open"


def test_bad_requests_get_a_400():
    client = create_app().test_client()
    assert client.post("/api/command", json={"text": "  "}).status_code == 400
    assert client.post("/api/command", json=["not", "an", "object"]).status_code == 400
    assert client.post("/api/action", json={"device": "toaster", "action": "on"}).status_code == 400


def test_a_delayed_action_waits_for_its_time():
    house = House()
    house.apply("oven", "on")
    house.apply("oven", "off", minutes=15)
    house.wait(10)
    assert house.state()["oven"] == "on" and house.waiting[0]["minutes"] == 5
    house.wait(10)
    assert house.state()["oven"] == "off" and house.waiting == []


def test_due_actions_happen_in_order_of_time():
    house = House()
    house.apply("window", "close", minutes=20)
    house.apply("window", "open", minutes=10)
    house.wait(30)
    assert house.state()["window"] == "closed"


def test_preview_does_not_touch_the_house():
    house = House()
    changes = house.preview([{"device": "lights", "action": "off", "room": None, "minutes": 10}])
    assert [minute for minute, _ in changes] == [0, 10]
    assert house.state()["lights"]["kitchen"] == "on" and house.waiting == []


def test_a_later_action_that_changes_nothing_is_not_a_difference():
    house = House()  # the oven is already off
    now = house.preview([{"device": "oven", "action": "off", "room": None, "minutes": 0}])
    later = house.preview([{"device": "oven", "action": "off", "room": None, "minutes": 10}])
    assert now == later

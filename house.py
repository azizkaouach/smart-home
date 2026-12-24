"""The simulated house: what each device is doing, and which actions are allowed.

This file knows nothing about language. It only receives clean instructions
such as ("window", "open").
"""
from copy import deepcopy

ROOMS = ("living room", "kitchen")
# Where the devices that exist only once are. Each room has its own light.
PLACES = {"oven": "kitchen", "window": "living room", "door": "living room"}
MIN_TEMP, MAX_TEMP, TEMP_STEP = 10, 30, 2

# For each device: the action, and the state the device ends up in.
ACTIONS = {
    "lights": {"on": "on", "off": "off"},
    "oven": {"on": "on", "off": "off"},
    "window": {"open": "open", "close": "closed"},
    "door": {"open": "open", "close": "closed"},
    "thermostat": {"up": +TEMP_STEP, "down": -TEMP_STEP},
}


class House:
    def __init__(self):
        self.lights = {room: "on" for room in ROOMS}
        self.thermostat = 20
        self.devices = {"window": "closed", "door": "closed", "oven": "off"}
        self.waiting = []  # actions for later, soonest first

    def state(self):
        return {"lights": dict(self.lights), "thermostat": self.thermostat, **self.devices}

    def apply(self, device, action, room=None, minutes=0):
        """Carry out one action, or put it on the waiting list if minutes > 0.
        Raises ValueError if it makes no sense."""
        if device not in ACTIONS or action not in ACTIONS[device]:
            raise ValueError(f"Cannot do '{action}' on '{device}'")
        if room is not None and room not in ROOMS:
            raise ValueError(f"There is no '{room}' in this house")
        if minutes:
            self.waiting.append({"device": device, "action": action, "room": room, "minutes": minutes})
            self.waiting.sort(key=lambda later: later["minutes"])
            return

        result = ACTIONS[device][action]
        if device == "lights":
            for name in [room] if room else ROOMS:
                self.lights[name] = result
        elif device == "thermostat":
            self.thermostat = max(MIN_TEMP, min(MAX_TEMP, self.thermostat + result))
        else:
            self.devices[device] = result

    def cancel(self, device, action, room=None):
        """Take an action off the waiting list. If only one of two lights is meant, the other stays."""
        left = []
        for later in self.waiting:
            if (later["device"], later["action"]) != (device, action) or room and later["room"] not in (None, room):
                left.append(later)
            elif room and later["room"] is None:
                left.append({**later, "room": next(other for other in ROOMS if other != room)})
        self.waiting = left

    def wait(self, minutes):
        """Move the clock forward and carry out every action whose time has come."""
        for later in self.waiting:
            later["minutes"] -= minutes
        due = [later for later in self.waiting if later["minutes"] <= 0]
        self.waiting = [later for later in self.waiting if later["minutes"] > 0]
        for later in due:
            self.apply(later["device"], later["action"], later["room"])

    def preview(self, actions):
        """What would happen, tried on a copy: a list of (minute, state) changes.

        Two readings of a sentence that give the same preview mean the same thing
        for this house, so there is no need to ask which one was meant.
        """
        copy = deepcopy(self)
        for action in actions:
            copy.apply(**action)
        minute, changes = 0, [(0, copy.state())]
        while copy.waiting:
            step = copy.waiting[0]["minutes"]
            copy.wait(step)
            minute += step
            if copy.state() != changes[-1][1]:
                changes.append((minute, copy.state()))
        return changes

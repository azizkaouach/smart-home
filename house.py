"""The simulated house: what each device is doing, and which actions are allowed.

This file knows nothing about language. It only receives clean instructions
such as ("window", "open").
"""

ROOMS = ("living room", "kitchen")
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

    def state(self):
        return {"lights": dict(self.lights), "thermostat": self.thermostat, **self.devices}

    def apply(self, device, action, room=None):
        """Carry out one action. Raises ValueError if it makes no sense."""
        if device not in ACTIONS or action not in ACTIONS[device]:
            raise ValueError(f"Cannot do '{action}' on '{device}'")
        if room is not None and room not in ROOMS:
            raise ValueError(f"There is no '{room}' in this house")

        result = ACTIONS[device][action]
        if device == "lights":
            for name in [room] if room else ROOMS:
                self.lights[name] = result
        elif device == "thermostat":
            self.thermostat = max(MIN_TEMP, min(MAX_TEMP, self.thermostat + result))
        else:
            self.devices[device] = result

"""Pragmatics: what "it" and "them" refer to, and every reading of a message.

The memory holds the devices named in the last three messages. "It" is the most
recent single device that fits the action: a door can be closed, an oven cannot.
"""
import re
from itertools import islice, product

from grammar import FILLERS, is_possible, parse, targets, why_impossible
from house import ACTIONS, ROOMS
from keyword_baseline import DEVICE_WORDS
from rules import NEW_CLAUSE, clauses, request_in

REMEMBERED_MESSAGES = 3
MOST_READINGS = 50  # with more, the sentence counts as not understood
NAMES = {**DEVICE_WORDS, "windows": "window", "doors": "door"}
MENTION = re.compile(rf"(?:\b({'|'.join(ROOMS)}) )?\b({'|'.join(sorted(NAMES, key=len, reverse=True))})\b"
                     rf"(?: (?:is )?in the ({'|'.join(ROOMS)}))?")


def mentions(text):
    """The devices named in a piece of text, with their room and number."""
    found = []
    for before, word, after in MENTION.findall(text.lower()):
        device = NAMES[word]
        room = (before or after or None) if device == "lights" else None
        found.append({"device": device, "room": room, "plural": word.endswith("s")})
    return found


def room_named(text):
    """The room of the lights, in a sentence the grammar cannot read. If both rooms are
    named, the room of the first light counts."""
    rooms = [room for room in ROOMS if room in text.lower()]
    return rooms[0] if len(rooms) == 1 else next((thing["room"] for thing in mentions(text) if thing["room"]), None)


TIME = re.compile(r"\b(?:in|for|after|at|until|till|before|by)\s+(?:\S+\s+){0,4}?(?:seconds?|minutes?|mins?|hours?|days?|oclock|o'clock|midnight|noon|[ap]m)\b"
                  r"|\bat (?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b(?! ?(?:degrees|°))"
                  r"|\b(?:later|tomorrow|tonight|until|when|while|if|unless|not now|not yet)\b")
OTHER_ROOM = re.compile(r"(?<!to the )\b(?:bedroom|bathroom|garage|hallway|hall|garden|basement|cellar|attic|office|balcony|upstairs|downstairs|corridor|toilet)\b")
OTHER_THING = re.compile(r"\b(?:oven|fridge|cupboard|car|shower|balcony) (?:door|light|lamp|window)s?\b")


NO_SUCH_TIME = 'I only understand times such as "in ten minutes", so I did nothing.'


def not_understood(text):
    """Why the house must not simply act: a part of the command that the grammar cannot
    read would change what the command means. None if there is no such part."""
    for part in split(text):
        if parse(part):
            continue
        words, part = sum(clauses(part), []), re.sub(FILLERS, " ", part.lower())
        if found := OTHER_THING.search(part):
            return f"I can't control the {found[0]}."
        if TIME.match(part.strip()):  # "At six, turn on the oven"
            return NO_SUCH_TIME
        if not request_in(words):
            continue
        if found := OTHER_ROOM.search(part):
            return f"There is no {found[0]} in this house."
        if TIME.search(part):
            return NO_SUCH_TIME
        if re.search(r"\b(?:or|except|apart from)\b", part):
            return "I'm not sure what you mean. What would you like me to do?"
    return None


class Memory:
    def __init__(self):
        self.messages = []   # one list of groups per message; a group was named together
        self.question = []   # the readings we asked about, while we wait for an answer

    def groups(self):
        return [group for message in self.messages for group in message]

    def remember(self, text, actions):
        """Store what the message named. If it named nothing, store what was changed."""
        groups = [group for part in split(text) if (group := mentions(part))]
        if not groups and actions:
            groups = [[{"device": a["device"], "room": a["room"], "plural": a["device"] == "lights" and not a["room"]}
                       for a in actions]]
        self.messages = (self.messages + [groups])[-REMEMBERED_MESSAGES:]


def refer(pronoun, action, groups):
    """The possible referents, as a list of choices. Each choice is a list of devices.

    Two passes: first the number must agree ("it" is one, "them" is several). If
    nothing agrees, "The lights are on. Turn it off" is still understood. "Them" can
    also be single devices from several messages.
    """
    for number_agrees in (True, False):
        for group in reversed(groups):
            fitting = []
            for thing in group:
                if action in ACTIONS[thing["device"]] and thing not in fitting:
                    fitting.append(thing)
            if pronoun == "them" and (len(fitting) > 1 or fitting and (fitting[0]["plural"] or not number_agrees)):
                return [fitting]
            if pronoun == "it" and (single := [thing for thing in fitting if not (thing["plural"] and number_agrees)]):
                return [[thing] for thing in single]
        everything = [thing for group in reversed(groups) for thing in group if action in ACTIONS[thing["device"]]]
        together = {(thing["device"], thing["room"]): thing for thing in everything}
        if pronoun == "them" and len(together) > 1:
            return [list(together.values())]
    only = [device for device in ACTIONS if action in ACTIONS[device]]
    return [[{"device": only[0], "room": None}]] if len(only) == 1 else []


def split(text):
    """Sentences, and then their parts if the grammar cannot read the sentence as a whole."""
    parts = []
    for sentence in re.split(r"[.!?;]+(?!\d)", text):
        parts += [sentence] if parse(sentence) else re.split(rf",|\b(?:but|so|because)\b|{NEW_CLAUSE}", sentence, flags=re.IGNORECASE)
    return [part for part in parts if part.strip()]


def to_actions(tree, groups):
    """One tree -> its possible lists of actions (several if "it" could be two things)."""
    choices, named = [], []
    for target in targets(tree):
        action, minutes = target["action"], target["minutes"] or 0
        if "pronoun" in target:
            referents = refer(target["pronoun"], action, groups + [named])
        elif target.get("any") and not is_possible(target):
            if target.get("senseless"):
                return []
            continue  # "turn everything off" does not concern the door
        elif is_possible(target):
            named.append({"device": target["device"], "room": target["room"],
                          "plural": target.get("word", "").endswith("s")})
            referents = [[target]]
        else:
            return []
        choices.append([[{"device": thing["device"], "action": action, "minutes": minutes,
                          "room": thing["room"] if thing["device"] == "lights" else None}
                         for thing in things] for things in referents])
    return [sum(choice, []) for choice in islice(product(*choices), MOST_READINGS + 1)] if choices else []


def contradicts(actions):
    """Opposite orders for one device at the same moment: "turn it on and off now"."""
    orders = {}
    for a in actions:
        orders.setdefault((a["device"], a["room"], a["minutes"]), set()).add(a["action"])
    return any(len(different) > 1 for different in orders.values())


def readings(text, memory):
    """Every reading of a message, as (list of lists of actions, trees). Each tree comes
    with its own readings and, if it was dropped, the reason: (tree, readings, reason).

    Trees but no readings: it is a command, but "it" refers to nothing we know, or
    the house cannot do it. No trees: this is not a command the grammar can read.
    """
    results, trees, groups = [[]], [], memory.groups()
    for part in split(text):
        found = parse(part)
        if found:
            options = []
            for tree in found:
                own = to_actions(tree, groups)
                options += own
                unknown = any("pronoun" in target for target in targets(tree))
                trees.append((tree, own, None if own else "refers to nothing we know" if unknown else why_impossible(tree)))
            # "Turn it on, then turn it off in 20 minutes" cannot mean both in 20 minutes.
            sensible = [actions for actions in options if not contradicts(actions)]
            if sensible and len(sensible) < len(options):
                options = sensible
                trees = [(tree, own, "contradicts itself" if any(map(contradicts, own)) else reason) for tree, own, reason in trees]
            results = [before + actions for before in results for actions in options]
        elif (words := sum(clauses(part), [])) and (intent := request_in(words)):
            # Not in the grammar, but the rules of step 3 recognise one action.
            device, action = {"heat_up": ("thermostat", "up"), "heat_down": ("thermostat", "down")}.get(
                intent) or intent.split("_")
            room = room_named(part) if device == "lights" else None
            results = [before + [{"device": device, "action": action, "minutes": 0, "room": room}] for before in results]
        groups = groups + [mentions(part)]
        if len(results) > MOST_READINGS:
            return [], trees
    return (results, trees) if trees else ([], [])

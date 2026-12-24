"""Syntax: reads a command with a small grammar, and finds every reading of it.

The key idea: a phrase such as "in the kitchen" or "in ten minutes" changes
everything below the point of the tree where it is attached.

    turn off [the oven and the lights] [in 10 minutes]    both wait
    turn off the oven and [the lights [in 10 minutes]]    only the lights wait

Same words, two trees: this is attachment ambiguity.
"""
import re
from functools import lru_cache

import nltk

from house import ACTIONS, PLACES, ROOMS
from keyword_baseline import DEVICE_WORDS
from rules import base, without_openers

LONGEST_WAIT = 720  # minutes

# A name such as NP_and is still a noun phrase. The part after "_" only says which
# kind, so that a phrase can only be attached where it makes a real difference.
GRAMMAR = nltk.CFG.fromstring("""
S       -> VP | VP_time | S_and | S_and PP_time | PP_time S_and | PP_time ',' S_and | S_and ',' PP_time
S_and   -> VP Conj VP | VP_time Conj VP | VP Conj VP_time | VP_time Conj VP_time | VP Conj S_and | VP_time Conj S_and
VP_time -> VP PP_time | PP_time VP | PP_time ',' VP | VP ',' PP_time
VP      -> V_part Part NP | V_part NP Part | V_part NP Part PP_except | V_part NP Part PP_place | V NP | V NP PP_except
VP      -> V_part NP Part Conj NP | V_part NP Part Conj NP_time
VP      -> NP Part | NP Part PP_place | NP Part PP_except | V_want NP Part | V_want NP V | V_sure NP Be Part | V_sure NP Be V
VP      -> V_make NP Degree

NP      -> NP_one | NP_and | NP_and PP_place | NP_and PP_except
NP_and  -> NP_one Conj NP_one | NP_one Conj NP_and
NP_and  -> NP_time Conj NP_one | NP_one Conj NP_time | NP_time Conj NP_time
NP_time -> NP_one PP_time
NP_one  -> Pron | N | Det N | N PP_place | Det N PP_place
NP_one  -> N_all | N PP_except | Det N PP_except | N_all PP_except | N_all PP_place
NP_one  -> N PP_place PP_except | Det N PP_place PP_except
N       -> Device | Room Device | Room Conj Room Device

PP_place  -> P_in NP_room | P_in NP_room Conj NP_room
PP_except -> P_except NP_out | P_except NP_out Conj NP_out | P_except PP_out
PP_out    -> P_in NP_room
PP_time   -> 'now' | P_in Number Minutes
NP_room   -> Room | Det Room | Det 'house' | 'both' 'rooms'
NP_out    -> NP_room | N | Det N | Det N PP_place

V_part  -> 'turn' | 'switch' | 'put' | 'shut'
V       -> 'open' | 'close' | 'shut' | 'raise' | 'lower' | 'start' | 'stop'
V_want  -> 'want' | 'need' | 'like'
V_make  -> 'make'
V_sure  -> 'make' 'sure'
Be      -> 'is' | 'are'
Part    -> 'on' | 'off' | 'out' | 'up' | 'down'
Degree  -> 'warmer' | 'hotter' | 'cooler' | 'colder'
Conj    -> 'and' | ',' | ',' 'and' | 'then' | 'and' 'then' | ',' 'then' | ',' 'and' 'then'
Det     -> 'the' | 'my' | 'a' | 'that' | 'this' | 'these' | 'those' | 'every' | 'both' | 'both' 'the' | 'all' | 'all' 'the' | 'all' 'of' 'the' | 'all' 'my'
Pron    -> 'it' | 'that' | 'this' | 'them' | 'them' 'both' | 'them' 'all' | 'both' 'of' 'them' | 'all' 'of' 'them'
N_all   -> 'everything'
Device  -> 'oven' | 'light' | 'lights' | 'lamp' | 'lamps' | 'one' | 'window' | 'windows' | 'door' | 'doors' | 'thermostat' | 'heating' | 'heat' | 'temperature' | 'house' | 'room' | 'place'
Room    -> 'kitchen' | 'living' 'room'
P_in    -> 'in' | 'after'
P_except -> 'except' | 'except' 'for' | 'but' | 'but' 'not' | 'apart' 'from'
Minutes -> 'minutes' | 'minute'
""" + "Number -> " + " | ".join(f"'{number}'" for number in range(1, LONGEST_WAIT + 1)))

PARSER = nltk.ChartParser(GRAMMAR)
VOCABULARY = {word for rule in GRAMMAR.productions() for word in rule.rhs() if isinstance(word, str)}

# What each verb, particle or adjective asks for.
MEANS = {"on": "on", "start": "on", "off": "off", "out": "off", "stop": "off", "open": "open", "close": "close", "shut": "close",
         "up": "up", "raise": "up", "warmer": "up", "hotter": "up",
         "down": "down", "lower": "down", "cooler": "down", "colder": "down"}

DEVICES = {**DEVICE_WORDS, "one": "lights", "windows": "window", "doors": "door", "heat": "thermostat",
           "house": "thermostat", "room": "thermostat", "place": "thermostat"}

ONES = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = dict(zip("twenty thirty forty fifty sixty".split(), range(20, 70, 10)))
NUMBERS = {word: value for value, word in enumerate(ONES, 1)} | TENS | {
    f"{ten} {one}": value + unit for ten, value in TENS.items() for unit, one in enumerate(ONES[:9], 1)}

# Words that can be left out without changing what the house should do.
FILLERS = (r"\b(?:and thanks|and thank you|while you['’]?re at it|please|just|again|too|also|as well|for me|for us|thanks|thank you|right away|immediately|quickly|"
           r"back|a bit|a little|completely|front|in here|only|then\W*$|if possible|if you (?:can|could|dont mind)|"
           r"when(?:ever)? you (?:can|(?:get|have) a (?:chance|minute|moment))|(?:will|would|can|could) you\W*$)(?!\w)")
MORE_OPENERS = r"^(?:(?:(?:actually|yes|yeah|alright|right|oh|possibly|kindly|(?:make|be) sure to) |i(?:d| would)? (?=want|need|like)|(?:would )?like you to |go ahead and |remember to |(?:can|could) we ))+"


# ---------- words ----------
def tokens(text):
    """"Could you turn the ovens off, please?" -> ["turn", "the", "oven", "off"]"""
    text = re.sub(r"['’]", "", text.lower())
    text = re.sub(r"(?<!\w)-(?=\d)", "minus ", text).replace("-", " ")
    for hours, minutes in (("half an hour", 30), ("an hour and a half", 90), ("an hour", 60)):
        text = re.sub(rf"\b{hours}\b", f"{minutes} minutes", text)
    for name, number in list(zip(ONES, range(1, 20))) + [(str(n), n) for n in range(1, 13)]:
        text = re.sub(rf"\b{name} hours?\b", f"{number * 60} minutes", text)
    text = re.sub(r"\bin a minute\b", "in 1 minutes", text)
    text = re.sub(r"\bright now\b", "now", re.sub(r"\bmins?\b", "minutes", text))
    for name in sorted(NUMBERS, key=len, reverse=True):
        text = re.sub(rf"\b{name}(?= minutes?\b)", str(NUMBERS[name]), text)
    text = re.sub(r"\b(\d+ minutes?) (?:from now|later)\b", r"in \1", text)
    text = re.sub(FILLERS, " ", text)
    words = re.findall(r"[a-z]+|\d+|,", text)
    # Commas next to a removed word have no job left.
    words = [word for i, word in enumerate(words) if word != "," or (0 < i < len(words) - 1 and words[i - 1] != ",")]
    text = " ".join(without_openers(words))
    text = re.sub(r"^, ", "", re.sub(MORE_OPENERS, "", text + " ")).strip()
    return [word if word in VOCABULARY else base(word) for word in without_openers(text.split())]


@lru_cache(maxsize=500)
def parse(text):
    """Every tree the grammar finds. An unknown word means no tree."""
    words = tokens(text)
    if not words or not set(words) <= VOCABULARY:
        return []
    return list(PARSER.parse(words))


# ---------- tree -> targets ----------
def subtrees(tree):
    return [child for child in tree if isinstance(child, nltk.Tree)]


def named_room(tree):
    """The room named below this node. Two rooms are the whole house: None."""
    words = " ".join(tree.leaves())
    rooms = [room for room in ROOMS if room in words]
    return rooms[0] if len(rooms) == 1 else None


def split_lights(targets):
    """"The lights" -> one target for each room, so that one of them can be left out."""
    return [{**target, "room": room} for target in targets
            for room in (ROOMS if target["device"] == "lights" and not target["room"] else [target["room"]])]


def left_out(target, exception):
    room = target["room"] or PLACES.get(target["device"])
    return (exception["device"] in (None, target["device"])) and (exception["room"] in (None, room))


def targets(tree):
    """What the words below this node are about, changed by the phrases attached to it."""
    kind = tree.label()
    if kind == "Pron":
        return [{"device": None, "pronoun": "them" if "them" in tree else "it", "room": None, "minutes": None}]
    if kind == "N":
        word = tree.leaves()[-1]
        return [{"device": DEVICES[word], "word": word, "room": named_room(tree), "minutes": None}]
    if kind == "N_all":
        return [{"device": device, "any": True, "room": None, "minutes": None} for device in ACTIONS]
    if kind == "NP_room":  # only used for exceptions: "except the kitchen"
        return [{"device": None, "room": named_room(tree), "minutes": None}]

    found, action = [], None
    for child in subtrees(tree):
        if child.label() in ("Part", "V", "Degree"):
            action = MEANS[child[0]]
        elif not child.label().startswith("PP") or child.label() == "PP_out":
            found += targets(child)
    for child in subtrees(tree):
        if child.label() == "PP_place":
            found = [{**target, "room": target["room"] or named_room(child)} for target in found]
        elif child.label() == "PP_time":
            minutes = 0 if child[0] == "now" else int(child[1][0])
            found = [{**target, "minutes": minutes if target["minutes"] is None else target["minutes"]} for target in found]
        elif child.label() == "PP_except":
            exceptions = targets(child)
            every = split_lights(found)
            found = [target for target in every if not any(left_out(target, out) for out in exceptions)]
            # Nothing was left out. "The kitchen light but not the living room light" still makes
            # sense. "The oven except the kitchen light" does not.
            contrast = "not" in child[0] and {t["device"] for t in found} == {out["device"] for out in exceptions}
            if len(found) == len(every) and not contrast:
                found = [{**target, "senseless": True} for target in found]
    if action:
        found = [{**target, "action": action} for target in found]
    return found


def is_possible(target):
    """Can this house do it? For example, there is no oven in the living room, and a window has no "off"."""
    if target.get("senseless") or target["action"] not in ACTIONS[target["device"]]:
        return False
    here = PLACES.get(target["device"])
    return here is None or target["room"] in (None, here)


SCHOOL_NAMES = {"Device": "N", "Room": "N", "Minutes": "N", "Number": "Num", "Be": "V", "Degree": "Adj",
                "N_all": "Pron"}
SCHOOL_WORDS = {",": "Punct", "then": "Adv", "now": "Adv", "and": "Conj", "house": "N"}


def why_impossible(tree):
    for target in targets(tree):
        if target["device"] and target["room"] and not target.get("any") and target["room"] != PLACES.get(target["device"], target["room"]):
            return f"there is no {target['device']} in the {target['room']}"
    return "impossible in this house"


def draw(tree):
    """The tree as nested lists for the page, with the usual names: ["VP", ["V", "open"], ...]."""
    if tree.leaves() == ["now"]:
        return ["AdvP", ["Adv", "now"]]
    label = SCHOOL_NAMES.get(tree.label(), tree.label().split("_")[0])
    if label != "Conj" and not subtrees(tree):
        return [label, " ".join(tree)]
    children = []
    for child in tree:
        if isinstance(child, str):  # a word directly below a phrase, such as a comma
            children.append([SCHOOL_WORDS[child], child])
        elif child.label() == "Conj":  # ", and then" is three words of three kinds
            children += [[SCHOOL_WORDS[word], word] for word in child]
        else:
            children.append(draw(child))
    if len(children) == 1 and children[0][0] == label:
        return children[0]  # NP above NP above NP says nothing new
    return [label, *children]

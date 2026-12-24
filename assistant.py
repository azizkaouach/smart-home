"""Understands a sentence and writes the reply.

interpret() handles one sentence alone. The classifiers guess first. With linguistics
on, the rules then check the guess and may correct it.

understand() adds the context: the grammar, the memory and the state of the house.
With linguistics off, only the classifiers' guess is used.
"""
import re
from functools import lru_cache
from itertools import groupby

from classifier import CHOSEN_ALPHA, CHOSEN_FEATURES, build, load
from context import mentions, not_understood, readings, refer, room_named, split
from grammar import MEANS, draw, parse, targets
from house import ROOMS
from keyword_baseline import DEVICE_WORDS
from rules import CONTROL, DEVICE, analyse, base, clauses, is_prohibition, request_in, tidy, without_openers

# Below this confidence the house asks instead of acting (see compare_models.py).
MINIMUM_CONFIDENCE = 0.40

ACTIONS = {
    "lights_on": ("lights", "on"), "lights_off": ("lights", "off"),
    "window_open": ("window", "open"), "window_close": ("window", "close"),
    "door_open": ("door", "open"), "door_close": ("door", "close"),
    "oven_on": ("oven", "on"), "oven_off": ("oven", "off"),
    "heat_up": ("thermostat", "up"), "heat_down": ("thermostat", "down"),
}


@lru_cache
def models():
    """Train both classifiers once, the first time they are needed."""
    rows = load("training.csv")
    texts = [row["text"] for row in rows]
    return {target: build(CHOSEN_FEATURES, CHOSEN_ALPHA).fit(texts, [row[target] for row in rows])
            for target in ("intent", "sentiment")}


def classify(text):
    """Return the most likely intent, how sure the model is, and the sentiment."""
    chances = models()["intent"].predict_proba([text])[0]
    best = chances.argmax()
    return (str(models()["intent"].classes_[best]), float(chances[best]),
            str(models()["sentiment"].predict([text])[0]))


ACT_OF_INTENT = {"ask_state": "question", "forbid": "prohibition", "report_problem": "problem",
                 "praise": "feedback", "unrelated": "other"}


def names_an_action(text):
    """Does the sentence say what to do ("lights off", "make it warmer")?"""
    words = [base(word) for word in re.findall(r"[a-z]+", text.lower())]
    return any(word in MEANS or word in ("turn", "switch", "change") for word in words)


def dialogue_act(rule_act, intent, text):
    """The rules decide first, by the form of the sentence. Otherwise the intent decides.
    A wish for an action is a request if the action is named, and a hint if it is not
    (the definition in data/LABELLING_GUIDE.md)."""
    if rule_act or intent in ACT_OF_INTENT:
        return rule_act or ACT_OF_INTENT[intent]
    return "request" if names_an_action(text) else "hint"


def interpret(text, linguistics=True):
    text = tidy(text)
    guess, confidence, guessed_sentiment = classify(text)
    rules = analyse(text) if linguistics else {"act": None, "intent": None, "sentiment": None, "reasons": []}
    intent = rules["intent"] or guess
    sentiment = rules["sentiment"] or guessed_sentiment
    lowered = text.lower()
    words = re.findall(r"[a-z]+", lowered)
    mentioned = next((DEVICE_WORDS[word] for word in words if word in DEVICE_WORDS), None)
    sure = rules["intent"] is not None or confidence >= MINIMUM_CONFIDENCE
    act = dialogue_act(rules["act"], intent, text) if linguistics else None
    device, action = ACTIONS.get(intent, (None, None))
    named = {thing["device"] for thing in mentions(text)}
    if act == "request" and not rules["intent"] and device and named and device not in named:
        sure = False  # "open the door" can never mean the window, whatever the classifier says
    if not sure:
        device = action = None
    return {
        "linguistics": linguistics,
        "guess": guess, "confidence": confidence, "guessed_sentiment": guessed_sentiment,
        "act": act, "reasons": rules["reasons"],
        "intent": intent, "sure": sure, "sentiment": sentiment,
        "device": device, "action": action, "mentioned": mentioned, "about": mentions(text),
        "asks_warmth": bool(re.search(r"\b(?:warm|hot|cold|cool)", lowered)),
        "options": [], "missing": None, "trees": [], "trouble": None, "cancelled": [], "partly": False,
        "actions": [{"device": device, "action": action, "minutes": 0,
                     "room": room_named(text) if device == "lights" else None}] if device else [],
    }


ASKS_ABOUT_IT = r"(?:and )?(?:is|are|was|were) (it|they)\b.*\b(on|off|open|closed|shut)\b"


def understand(text, house, memory, linguistics=True):
    """interpret(), then the context, which fills in:

    actions   what to do now or later
    options   the readings to choose from, if the house has to ask
    missing   the action whose "it" we could not find, for example "off"
    trouble   why the house does nothing, if a part of the command was not understood
    cancelled the waiting actions that are no longer wanted
    trees     the syntax trees, for the page
    """
    text = tidy(text)
    if linguistics and (said := CANCEL.match(text)) and (rest := text[said.end():]).strip():
        cancelled = to_cancel(said[0], house.waiting)  # "Never mind, open the door"
        result = understand(rest, house, memory)
        return {**result, "cancelled": cancelled + result["cancelled"]}
    result = interpret(text, linguistics)
    rule_sentiment = analyse(text)["sentiment"]
    if not linguistics:
        return result

    if not result["about"] and (asked := re.match(ASKS_ABOUT_IT, text.lower())):
        pronoun = "it" if asked[1] == "it" else "them"
        referents = refer(pronoun, {"closed": "close", "shut": "close"}.get(asked[2], asked[2]), memory.groups())
        if len(referents) == 1:
            result.update(act="question", intent="ask_state", sure=True, actions=[], about=referents[0],
                          reasons=[f'Question: "{asked[1]}" is {join([name(t["device"], t["room"]) for t in referents[0]])}'])
    question, memory.question = memory.question, []
    found, trees = readings(text, memory)
    result["trees"] = [{"tree": draw(tree), "means": [phrase(actions) for actions in own], "dropped": reason}
                       for tree, own, reason in trees]
    if not rule_sentiment and trees and all(parse(part) for part in split(text)):
        result["sentiment"] = "neutral"  # nothing but a command: the speaker shows no feeling
    if question and not trees:
        chosen = answer_to(question, text)
        if chosen is not None:
            result.update(actions=chosen, act="answer", sure=True, intent="answer",
                          reasons=["Answer to my question" if chosen else "You cancelled my question"])
    elif found:
        # Readings with the same effect on this house are the same reading.
        different = {repr(house.preview(actions)): actions for actions in reversed(found)}
        choices = list(different.values())[::-1]
        result.update(act="request", sure=True, intent="request", reasons=[explain(trees, found, choices)])
        if len(choices) == 1:
            result["actions"] = choices[0]
            result["reasons"] += who_is_it(trees[0][0], choices[0])
        else:
            result.update(actions=[], options=[phrase(actions) for actions in choices])
            memory.question = choices
        result["partly"] = partly(text)
    elif trees and (unknown := next((t for t in targets(trees[0][0]) if "pronoun" in t), None)):
        result.update(actions=[], act="request", missing=unknown["action"],
                      reasons=[f'A command, but nothing we talked about fits "{unknown["pronoun"]}"'])
    elif trees:
        reason = next((reason for _, _, reason in trees if reason), None) or "I can't do that in this house"
        result.update(actions=[], act="request", sure=True, trouble=sentence(reason))
    else:
        result["partly"] = bool(result["actions"]) and partly(text)
    if result["act"] == "request" and (trouble := not_understood(text)):
        result.update(actions=[], options=[], sure=True, trouble=trouble)
        memory.question = []
    if result["intent"] != "answer" and said:
        result.update(act="prohibition", intent="forbid", sure=True, actions=[], options=[], trouble=None,
                      cancelled=to_cancel(text, house.waiting), sentiment=rule_sentiment or "neutral")
    elif result["act"] == "prohibition":
        result["cancelled"] = forbidden(text, house.waiting, memory)
    memory.remember(text, result["actions"])
    return result


# "Cancel that", "Never mind the window", "Don't do that", up to the next clause.
CANCEL = re.compile(r"\W*(?:(?:no|please|actually|oh),? )*(?:cancel|never ?mind|forget|(?:don['’]?t|do not) do)"
                    r"(?: (?:it|that|this|them|everything|(?:about )?(?:the|my) [^,.!;]*?))?(?: please)?(?:\W*$|\s*[,.!;]+\s*|\s+and\s+)",
                    re.IGNORECASE)


def to_cancel(text, waiting):
    """"Cancel the oven": the waiting actions for the devices named, or all of them."""
    devices = {thing["device"] for thing in mentions(text)}
    return [{key: later[key] for key in ("device", "action", "room")} for later in waiting
            if not devices or later["device"] in devices]


def forbidden(text, waiting, memory):
    """The waiting actions that a prohibition is about: "Don't turn off the oven"."""
    words = [base(word) for word in re.findall(r"[a-z]+", text.lower())]
    actions = {MEANS[word] for word in words if word in MEANS}
    keep = bool({"leave", "keep"} & set(words))  # here "on" is the state to keep, not the action to stop
    things = mentions(text)
    pronoun = next((word for word in words if word in ("it", "them")), None)
    if not things and pronoun and actions:
        things = sum(refer(pronoun, min(actions), memory.groups()), [])
    return [{"device": later["device"], "action": later["action"], "room": thing["room"] or later["room"]}
            for later in waiting for thing in things
            if later["device"] == thing["device"] and (None in (later["room"], thing["room"]) or later["room"] == thing["room"])
            and (not actions or (later["action"] in actions) != keep)]


def partly(text):
    """Is there a part of the command that nobody has read? "Turn on the oven and the fan"."""
    parts = split(text)
    for part in parts:
        words = sum(clauses(part), [])
        if not words or parse(part) or is_prohibition(words):
            continue
        first = (without_openers(words) or [""])[0]
        if "and" in words if request_in(words) else len(parts) > 1 and base(first) in CONTROL:
            return True
    return False


NUMBER = re.compile(r"(?:no )?(?:(?:i (?:mean|meant|want|said)|id like) )?(?:the |option |number )*"
                    r"(1|2|3|4|one|two|three|four|first|second|third|fourth)(?: one| option)?(?: please| thanks| thank you)*")
PLACE = {"1": 0, "one": 0, "first": 0, "2": 1, "two": 1, "second": 1, "3": 2, "three": 2, "third": 2,
         "4": 3, "four": 3, "fourth": 3}


def answer_to(question, text):
    """The reading chosen by "1", "the second one" or "the door". None: not an answer."""
    said = " ".join(re.findall(r"[a-z0-9]+", re.sub(r"['’]", "", text.lower())))
    if number := NUMBER.fullmatch(said):
        return question[PLACE[number[1]]] if PLACE[number[1]] < len(question) else None
    if re.fullmatch(r"both(?: of them)?(?: please)?", said):
        devices = [a["device"] for actions in question for a in actions]
        return sum(question, []) if len(set(devices)) == len(devices) else None
    # Only a device and small words: "The door is broken!" also names a device, but chooses nothing.
    chosen = re.sub(r"\bnot (?:the )?(?:kitchen |living room )?\w+", "", said)
    others = re.sub(rf"{DEVICE}|\b(?:kitchen|living room|the|my|in|no|i|mean|meant|just|only|please|and)\b", "", chosen)
    named = [(thing["device"], thing["room"]) for thing in mentions(chosen)]
    if named and not others.strip():
        matching = [actions for actions in question if [(a["device"], a["room"]) for a in actions] == named]
        return matching[0] if len(matching) == 1 else None
    if said.split()[:1] and said.split()[0] in ("no", "not", "neither", "none", "cancel", "never", "nothing", "forget"):
        return []
    return None


def who_is_it(tree, actions):
    """For the page: what "it" was taken to mean."""
    words = targets(tree)
    if len(words) == len(actions):
        return [f'"{word["pronoun"]}" is {name(a["device"], a["room"])}' for word, a in zip(words, actions) if "pronoun" in word]
    if len(words) == 1 and "pronoun" in words[0]:
        return [f'"{words[0]["pronoun"]}" is {join([name(a["device"], a["room"]) for a in actions])}']
    return []


def explain(trees, found, choices):
    """One line for the page: how many readings there were and what became of them."""
    if len(choices) > 1:
        return f"{len(choices)} readings with different results, so I ask"
    if len(trees) > 1:
        return f"{len(trees)} trees, but only one possible result"
    return "Command read by the grammar, one reading"


VERBS = {"on": "turn on", "off": "turn off", "open": "open", "close": "close", "up": "turn up", "down": "turn down"}


def name(device, room=None):
    if device == "lights":
        return f"the {room} light" if room else "the lights"
    return "the heating" if device == "thermostat" else f"the {device}"


def remembered(memory):
    """The devices in memory, most recent first, for the page."""
    things = [name(thing["device"], thing["room"]) for group in reversed(memory.groups()) for thing in group]
    return list(dict.fromkeys(things))


def join(parts):
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def phrase(actions):
    """A list of actions in words: "turn off the oven now and the lights in 10 minutes"."""
    delays = {action["minutes"] for action in actions}
    pieces, last_verb = [], None
    for (verb, minutes), group in groupby(actions, key=lambda a: (VERBS[a["action"]], a["minutes"])):
        when = f" in {minutes} minute{'s' * (minutes != 1)}" if minutes else " now" if len(delays) > 1 else ""
        things = join([name(a["device"], a["room"]) for a in group])
        pieces.append(f"{things}{when}" if verb == last_verb else f"{verb} {things}{when}")
        last_verb = verb
    return join(pieces)


def describe(device, state):
    if device == "lights":
        if len(set(state["lights"].values())) == 1:
            return f"both lights are {state['lights'][ROOMS[0]]}"
        return " and ".join(f"the {room} light is {value}" for room, value in state["lights"].items())
    if device == "thermostat":
        return f"the thermostat is at {state['thermostat']}°C"
    return f"the {device} is {state[device]}"


def confirm(actions, state):
    """What has changed, and what will change later."""
    now = [action for action in actions if not action["minutes"]]
    later = [action for action in actions if action["minutes"]]
    done = []
    for action in now:
        text = (f"the {action['room']} light is {action['action']}" if action["room"]
                else describe(action["device"], state))
        if text not in done:
            done.append(text)
    return " ".join(([sentence(join(done))] if done else []) + ([f"I will {phrase(later)}."] if later else []))


def sentence(text):
    return text[0].upper() + text[1:] + "."


def reply_for(result, state):
    """The sentence the assistant says back."""
    intent, mentioned = result["intent"], result["mentioned"]
    opening = "I'm sorry about that. " if result["sentiment"] == "negative" else ""

    if result["trouble"]:
        return opening + result["trouble"]
    if result["options"]:
        choices = " ".join(f"{number}. {sentence(option)}" for number, option in enumerate(result["options"], 1))
        return opening + f"Do you mean: {choices}"
    if result["missing"]:
        return opening + f"What should I {VERBS[result['missing']]}?"
    if result["cancelled"]:
        opening += f"Okay, I won't {phrase([{**one, 'minutes': 0} for one in result['cancelled']])}. "
        if not result["actions"]:
            return opening.strip()
    if result["actions"]:
        return opening + confirm(result["actions"], state) + (" I did not understand the rest." if result["partly"] else "")
    if intent == "answer":
        return "Okay, I won't change anything."
    if not result["sure"]:
        return opening + "I'm not sure what you mean. What would you like me to do?"
    if intent == "ask_state":
        if result["about"]:
            parts = [f"the {thing['room']} light is {state['lights'][thing['room']]}" if thing["room"]
                     else describe(thing["device"], state) for thing in result["about"]]
        elif result["asks_warmth"]:
            parts = [describe("thermostat", state)]
        else:
            parts = [describe(device, state) for device in ("window", "door", "oven", "lights", "thermostat")]
        return opening + sentence(join(list(dict.fromkeys(parts))))
    if intent == "report_problem":
        about = f"the {mentioned}" if mentioned else "it"
        return f"I'm sorry about that. What would you like me to do about {about}?"
    if intent == "forbid":
        return opening + "Okay, I won't change anything."
    if intent == "praise":
        return "Thank you, I'm glad you like it!"
    if mentioned:
        return opening + f"Okay. Would you like me to do something about the {mentioned}?"
    return opening + "I can only help with the lights, heating, door, window and oven."

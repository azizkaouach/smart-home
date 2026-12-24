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
from context import mentions, readings, refer, split
from grammar import MEANS, draw, parse, targets
from house import ROOMS
from keyword_baseline import DEVICE_WORDS
from rules import analyse, base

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
    guess, confidence, guessed_sentiment = classify(text)
    rules = analyse(text) if linguistics else {"act": None, "intent": None, "sentiment": None, "reasons": []}
    intent = rules["intent"] or guess
    sentiment = rules["sentiment"] or guessed_sentiment
    lowered = text.lower()
    words = re.findall(r"[a-z]+", lowered)
    mentioned = next((DEVICE_WORDS[word] for word in words if word in DEVICE_WORDS), None)
    sure = rules["intent"] is not None or confidence >= MINIMUM_CONFIDENCE
    device, action = ACTIONS.get(intent, (None, None)) if sure else (None, None)
    room = next((room for room in ROOMS if room in lowered), None)
    return {
        "linguistics": linguistics,
        "guess": guess, "confidence": confidence, "guessed_sentiment": guessed_sentiment,
        "act": dialogue_act(rules["act"], intent, text) if linguistics else None, "reasons": rules["reasons"],
        "intent": intent, "sure": sure, "sentiment": sentiment,
        "device": device, "action": action, "mentioned": mentioned, "about": mentions(text),
        "asks_warmth": bool(re.search(r"\b(?:warm|hot|cold|cool)", lowered)),
        "room": room, "options": [], "missing": None, "trees": [],
        "actions": [{"device": device, "action": action, "minutes": 0,
                     "room": room if device == "lights" else None}] if device else [],
    }


ASKS_ABOUT_IT = r"(?:and )?(?:is|are|was|were) (it|they)\b.*\b(on|off|open|closed|shut)\b"


def understand(text, house, memory, linguistics=True):
    """interpret(), then the context, which fills in:

    actions   what to do now or later
    options   the readings to choose from, if the house has to ask
    missing   the action whose "it" we could not find, for example "off"
    trees     the syntax trees, for the page
    """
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
    elif trees and (unknown := next((t for t in targets(trees[0][0]) if "pronoun" in t), None)):
        result.update(actions=[], act="request", missing=unknown["action"],
                      reasons=[f'A command, but nothing we talked about fits "{unknown["pronoun"]}"'])
    memory.remember(text, result["actions"])
    return result


def answer_to(question, text):
    """The reading chosen by "1", "the second one" or "the door". None: not an answer."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    if words and words[0] in ("no", "neither", "none", "cancel", "never", "nothing", "forget"):
        return []
    if len(words) > 5:
        return None
    for names, actions in zip((("1", "one", "first"), ("2", "two", "second"), ("3", "three", "third"),
                               ("4", "four", "fourth")), question):
        # "The second one" contains "one", so "one" only counts when it comes first.
        if any(name in words[:2] and (name != "one" or words[0] == "one") for name in names):
            return actions
    named = [(thing["device"], thing["room"]) for thing in mentions(text)]
    matching = [actions for actions in question if named and [(a["device"], a["room"]) for a in actions] == named]
    return matching[0] if len(matching) == 1 else None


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
        return f"{len(trees)} syntax trees, but only one result is possible in this house"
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

    if result["options"]:
        choices = " ".join(f"{number}. {sentence(option)}" for number, option in enumerate(result["options"], 1))
        return opening + f"Do you mean: {choices}"
    if result["missing"]:
        return opening + f"What should I {VERBS[result['missing']]}?"
    if result["actions"]:
        return opening + confirm(result["actions"], state)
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
    return opening + "I can only help with the lights, heating, door, window and oven."

"""The test of step 4: "it", "them" and ambiguous commands, on data/dialogues.csv.

    .venv\\Scripts\\python evaluate_dialogues.py

Each dialogue starts from its own house. The earlier sentences are said first, then
the tested sentence. The answer is correct if the house does exactly what `expected`
says: the right changes now and later and no others, or a question.

Do not use the results to improve the rules.
"""
import csv
import re
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path

from assistant import interpret, understand
from context import Memory, mentions
from house import ACTIONS, ROOMS, House

FOLDER = Path(__file__).parent


# ---------- reading the file ----------
def parse_states(text):
    """"lights=off in 10; oven=on" -> [("kitchen light", "off", 10), ...]"""
    found = []
    for item in filter(None, (part.strip() for part in text.split(";"))):
        thing, value, minutes = re.fullmatch(r"([a-z ]+?)\s*=\s*(\w+)(?: in (\d+))?", item.lower()).groups()
        things = [f"{room} light" for room in ROOMS] if thing == "lights" else [thing]
        found += [(one, value, int(minutes or 0)) for one in things]
    return found


def put(house, thing, value):
    """Set one thing of a house directly."""
    if thing == "thermostat":
        house.thermostat = int(value)
    elif thing.endswith(" light"):
        house.lights[thing.removesuffix(" light")] = value
    else:
        house.devices[thing] = value


def timeline(house, changes):
    """The list of (minute, state) that `changes` lead to, like House.preview(). What was
    already waiting in the house still happens."""
    copy, now, steps = deepcopy(house), 0, []
    for minute in sorted({0} | {minutes for _, _, minutes in changes} | {later["minutes"] for later in house.waiting}):
        copy.wait(minute - now)
        now = minute
        for thing, value, minutes in changes:
            if minutes == minute:
                put(copy, thing, value)
        if not steps or copy.state() != steps[-1][1]:
            steps.append((minute, copy.state()))
    return steps


def start_house(text):
    house = House()
    for thing, value, _ in parse_states(text):
        put(house, thing, value)
    return house


def carry_out(result, house):
    for unwanted in result["cancelled"]:
        house.cancel(**unwanted)
    for action in result["actions"]:
        house.apply(**action)


# ---------- the systems we compare ----------
def rules_off(text, house, memory):
    return interpret(text, linguistics=False)


def step_3(text, house, memory):
    return interpret(text)


def last_device(text, house, memory):
    """Step 3, but "it" and "them" are always the last device named, even if it does not fit."""
    result = interpret(text)
    named = [thing for group in memory.groups() for thing in group]
    verb = re.search(r"\b(on|off|open|close|shut|up|down)\b", text.lower())
    if re.search(r"\b(it|them)\b", text.lower()) and not mentions(text) and named and verb:
        action = verb[1].replace("shut", "close")
        fits = action in ACTIONS[named[-1]["device"]]
        result["actions"] = [{"device": named[-1]["device"], "room": named[-1]["room"], "action": action,
                              "minutes": 0}] if fits else []
    memory.remember(text, [])
    return result


SYSTEMS = {"rules off": rules_off, "step 3": step_3, "last device": last_device, "step 4": understand}


def run(system, row):
    """Returns (what happened, was it correct): done, asked or nothing."""
    house, memory = start_house(row["start"]), Memory()
    for sentence in filter(None, (part.strip() for part in row["said_before"].split("|"))):
        carry_out(system(sentence, house, memory), house)
    before = deepcopy(house)
    result = system(row["sentence"], house, memory)
    carry_out(result, house)
    after = house.preview([])
    asked = bool(result["options"] or result["missing"] or result["trouble"] or (not result["actions"] and not result["sure"]))
    happened = "ask" if asked else "nothing" if after == timeline(before, []) else "act"

    expected = row["expected"].strip().lower()
    if expected == "ask":
        return happened, asked
    if expected == "cancel":
        before.waiting = []
    changes = [] if expected in ("nothing", "cancel") else parse_states(expected)
    # Only the tested sentence counts: the expected changes are applied to the house as this
    # system left it after the earlier sentences, even if it made a mistake there.
    return happened, not asked and after == timeline(before, changes)


def agreement(rows, other):
    """In how many dialogues did two readers expect the same result? Returns the ids that differ."""
    second = {row["id"]: row["expected"].strip().lower() for row in other}
    differ = []
    for row in rows:
        house, memory = start_house(row["start"]), Memory()
        for sentence in filter(None, (part.strip() for part in row["said_before"].split("|"))):
            carry_out(understand(sentence, house, memory), house)
        a, b = row["expected"].strip().lower(), second[row["id"]]
        same = a == b if "ask" in (a, b) else (
            timeline(house, [] if a == "nothing" else parse_states(a))
            == timeline(house, [] if b == "nothing" else parse_states(b)))
        if not same:
            differ.append(row["id"])
    return differ


def load(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def main(path=FOLDER / "data" / "dialogues.csv"):
    rows = load(path)
    groups = [("all", rows)] + [(kind, [row for row in rows if row["type"] == kind])
                                for kind in dict.fromkeys(row["type"] for row in rows)]
    outcomes = {name: {row["id"]: run(system, row) for row in rows} for name, system in SYSTEMS.items()}
    lines = ["CORRECT RESULTS, number of dialogues", f"{'':<14}{'n':>4}" + "".join(f"{name:>14}" for name in SYSTEMS)]
    for group, members in groups:
        lines.append(f"{group:<14}{len(members):>4}" + "".join(
            f"{sum(outcomes[name][row['id']][1] for row in members):>14}" for name in SYSTEMS))
    lines += ["", "THE MISTAKES", f"{'':<34}" + "".join(f"{name:>14}" for name in SYSTEMS)]
    kinds = {"act": "did something wrong", "ask": "asked without need", "nothing": "did nothing, but should have"}
    for kind, label in kinds.items():
        counts = [Counter(happened for happened, correct in outcomes[name].values() if not correct)[kind] for name in SYSTEMS]
        lines.append(f"{label:<34}" + "".join(f"{count:>14}" for count in counts))
    summary = "\n".join(lines) + "\n"
    print(summary)
    return rows, outcomes, summary


if __name__ == "__main__":
    rows, outcomes, summary = main(*sys.argv[1:2])
    if len(sys.argv) == 1:
        (FOLDER / "results" / "dialogues_summary.txt").write_text(summary, encoding="utf-8")
        with (FOLDER / "results" / "dialogues_answers.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["id", "type", "start", "said_before", "sentence", "expected",
                             *(f"{name}{end}" for name in SYSTEMS for end in ("", " correct"))])
            for row in rows:
                writer.writerow([*(row[key] for key in ("id", "type", "start", "said_before", "sentence", "expected")),
                                 *(value for name in SYSTEMS for value in outcomes[name][row["id"]])])

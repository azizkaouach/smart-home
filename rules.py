"""The linguistic rules. They check the classifier's guess and may correct it.

The rules look at grammar, which the classifier cannot see: which word is negated,
who the subject is, and whether a sentence is a command or a question.

analyse(text) works in this order:
1. split the sentence into clauses, and reduce words to their base form
2. decide the DIALOGUE ACT: question, prohibition, problem, request or feedback
3. decide the SENTIMENT, using negation, "but" and irony
"""
import re

from keyword_baseline import DEVICE_WORDS

# ---------- morphology: word forms -> base form ----------
FORMS = {
    "open": "opens opened opening unlock", "close": "closes closed closing shut shuts shutting lock locked locking",
    "turn": "turns turned turning", "switch": "switches switched switching", "put": "puts putting",
    "raise": "raises raised raising increase increased increasing",
    "lower": "lowers lowered lowering decrease decreased decreasing reduce reduced reducing",
    "start": "starts started starting preheat", "stop": "stops stopped stopping kill",
    "heat": "heats heated heating", "change": "changes changed changing", "touch": "touches touched touching",
    "let": "lets letting", "keep": "keeps kept keeping", "leave": "leaves left leaving",
    "make": "makes made making", "work": "works worked working", "flicker": "flickers flickered flickering",
}
BASE = {form: base for base, forms in FORMS.items() for form in forms.split()}
CONTROL = {"open", "close", "turn", "switch", "put", "raise", "lower", "start", "stop", "heat", "change",
           "touch", "let", "bother", "cut", "bring"}
OTHER_COMMANDS = {"make", "tell", "give", "show", "play", "find", "set", "send", "remind", "warm", "cool"}

DEVICE = r"\b(?:windows?|doors?|oven|lights?|lamps?|thermostat|heating|temperature)\b"
STATE = r"\b(?:open|closed|shut|on|off)\b"

# ---------- a small emotion dictionary (written by hand, incomplete) ----------
POSITIVE = set("""good great nice lovely beautiful wonderful perfect perfectly excellent amazing brilliant brilliantly
    fantastic happy happier glad love safe enjoy cosy comfortable helpful impressed best better excited pleasant
    delightful superb awesome wow well""".split())
NEGATIVE = set("""bad awful terrible horrible annoying annoyed useless hate angry furious mad crazy unbearable disgusting
    stupid ridiculous scary worried tired sick fed miserable miserably worse worst ruining ugh yuck
    disappointed frustrating irritating dreadful upset""".split())
COMPARATIVES = {"happier", "better", "nicer", "cosier", "worse"}
NEGATORS = set("not dont cant cannot isnt arent wasnt never no wont doesnt didnt couldnt shouldnt hardly".split())
# "Like" is an emotion only as the verb of I/we ("I really like it"), not in "looks like".
LIKE_AS_VERB = re.compile(r"\b((?:i|we)(?: (?!would|feel|look|smell)\w+){0,2}) like\b")


# "And" joins two clauses if a verb follows: "Close the door and don't open the window".
# Otherwise it joins two things: "the oven and the lights".
NEW_CLAUSE = (r"\band (?=(?:please |then )?(?:don['’]?t|do not|never|leave|keep|open|close|shut|turn|switch|put|raise|lower|"
              r"start|stop|make)\b)")


def tidy(text):
    """Other ways to type an apostrophe or "do not"."""
    return re.sub(r"\b(do)(?=not\b)", r"\1 ", re.sub("[‘´ʼ`]", "'", text), flags=re.IGNORECASE)


def clauses(text):
    """Split at punctuation, "but" and "and" before a verb. Returns lists of simple lower-case words."""
    parts = re.split(rf"[,.!?;:]+|\bbut\b|{NEW_CLAUSE}", text.lower())
    parts = [re.sub(r"['’]", "", part) for part in parts]
    return [words for words in (re.findall(r"[a-z]+", part) for part in parts) if words]


def base(word):
    return BASE.get(word, word)


# ---------- syntax: commands ----------
OPENERS = re.compile(r"^(?:please|just|now|so|then|hey|ok|okay|and|well|also|lets|you can|"
                     r"(?:i (?:want|need)|id like|i would like) you to|(?:would|do) you mind|(?:can|could|will|would) you|do(?! not)|"
                     r"why (?:dont|not) (?:you|we)|why not|(?:dont|do not|never) (?:forget|hesitate) to) ")


def without_openers(words):
    text = " ".join(words) + " "
    while OPENERS.match(text):
        text = OPENERS.sub("", text, count=1)
    return text.split()


def command_in(words):
    """The device intent named in a clause, or None: "switch that oven off" -> oven_off."""
    verbs = {base(word) for word in words if word != "heating"}
    named = [DEVICE_WORDS.get(word.rstrip("s"), DEVICE_WORDS.get(word)) for word in words]
    device = next((name for name in named if name), None)
    if device in ("window", "door"):
        for action in ("open", "close"):
            if action in verbs:
                return f"{device}_{action}"
    if device in ("lights", "oven"):
        for action in ("off", "on"):
            if action in words:
                return f"{device}_{action}"
        if verbs & {"stop", "close", "cut"}:
            return f"{device}_off"
        if verbs & {"start", "heat"}:
            return f"{device}_on"
    if device == "thermostat" or "it" in words:
        if verbs & {"raise"} or (device or "turn" in verbs) and "up" in words or {"warmer", "hotter"} & set(words):
            return "heat_up"
        if verbs & {"lower"} or (device or "turn" in verbs) and "down" in words or {"cooler", "colder"} & set(words):
            return "heat_down"
    if device is None and {"house", "room", "place"} & set(words):
        if words[0] in ("warm", "heat"):
            return "heat_up"
        if words[0] == "cool":
            return "heat_down"
    return None


OPPOSITE = {"on": "off", "off": "on", "open": "close", "close": "open"}


def request_in(words):
    """An imperative has no subject: once polite openers are gone, a verb comes first."""
    rest = without_openers(words)
    if not rest:
        return None
    # Commands can also have no verb at all: "Kitchen light off, please".
    if re.fullmatch(rf"(?:all )?(?:the )?(?:kitchen |living room )?{DEVICE} {STATE}(?: please| now)*", " ".join(rest)):
        return command_in(rest)
    wants = re.match(r"i (?:want|need|would like) (?:the|it|my|this|that)\b", " ".join(rest))
    make_sure = rest[:2] == ["make", "sure"]
    if make_sure and NEGATORS & set(rest) and (found := command_in(rest)):
        device, action = found.split("_")  # "make sure the door is not open" -> close it
        return f"{device}_{OPPOSITE[action]}" if action in OPPOSITE else None
    if base(rest[0]) in CONTROL | {"make", "warm", "cool"} or wants or make_sure:
        return command_in(rest)
    return None


# ---------- pragmatics: dialogue acts ----------
def is_question(text):
    if re.search(r"\b(?:outside|weather|mind)\b", text):
        return False
    about_house = re.search(DEVICE, text)
    if about_house and re.match(r"(?:is|are|was|were|did|has|have|does|do(?! not)|which|what|whats|how|who|why (?:on earth )?(?:is|are))\b", text):
        return True
    if about_house and re.search(r"\b(?:know|wonder|remember|tell me|check|see|sure) (?:if|whether)\b", text):
        return True
    if re.search(r"\b(?:check|tell me) (?:the|my)\b", text) and about_house:
        return True
    return bool(re.match(r"(?:how (?:warm|hot|cold)|is it (?:warm|hot|cold|cool)\w*)\b", text))


def is_reminder(text):
    """Two negatives make a request: "Don't forget to close the window"."""
    return bool(re.search(r"\b(?:dont|do not|never) (?:forget|hesitate) to\b", text))


def is_prohibition(words):
    text = " ".join(words)
    if re.match(r"why (?:dont|not)\b", text) or is_reminder(text):
        return False
    if re.search(r"\b(?:no need (?:to|for)|under no circumstances|on no account|at no time|"
                 r"no reason to|neednt|(?:nobody|no one) (?:should|must|may|can|is allowed)|forbidden to|not allowed to|avoid \w+ing)\b", text):
        return True
    if text.startswith("not the ") or re.search(r"\brather you didnt\b", text):
        return True
    if re.search(rf"\bdont want (?:you to|.*{DEVICE}.*{STATE})", text):
        return True
    # "leave the window closed", "keep the oven on", "leave the heating alone"
    rest = without_openers(words)
    if rest and rest[0] in ("leave", "keep") and re.search(rf"(?:{DEVICE}|\bit\b).*(?:{STATE}|\balone\b|\bas (?:it is|they are)\b)", text):
        return True
    if rest and rest[0] == "stop" and len(rest) > 1 and rest[1].endswith("ing") and base(rest[1]) in CONTROL and rest[1] != "heating":
        return True
    # A negator followed closely by an action. If a device is the subject, it is a
    # problem and not a prohibition: "the window doesn't open". "Should" is the exception.
    for match in re.finditer(r"\b(dont|do not|never|shouldnt|should not|mustnt|must not|(?:can|could|will|would) you (?:please )?not)\b", text):
        before, after = text[:match.start()], text[match.end():].split()[:4]
        has_subject = re.search(rf"{DEVICE}|\bit\b|\bthey\b", before) and "should" not in match[1] and "must" not in match[1]
        if not has_subject and any(base(word) in CONTROL for word in after if word != "heating"):
            return True
    return False


def is_problem(words, device_mentioned):
    text = " ".join(words)
    subject = rf"(?:{DEVICE}|\bit\b)" if device_mentioned else DEVICE
    if re.search(rf"{subject}.*\b(?:wont|doesnt|isnt|arent|dont|didnt|cant|never|stopped|stuck|broken|flicker\w*|wrong|keeps? \w+ing|(?:is|are) .*again)\b", text):
        return True
    return bool(re.search(r"\b(?:nothing works|never listen|not what i (?:asked|wanted)|i asked you|broken \w+|wrong (?:window|door|lights?|temperature))\b", text))


def is_event(words):
    """A device as subject + a past-tense verb describes what happened: "The door
    opened by itself". It is not a command, so the house must not repeat the action."""
    return bool(re.match(rf"(?:oh |and |so )*(?:the|my|this|that|your) (?:kitchen |living room |front )?{DEVICE} "
                         r"(?:just |suddenly |also |has |have )*(?:\w+ed|made|went|came|got|shut)\b", " ".join(words)))


def is_statement(words):
    """Somebody did it ("My brother opened the door"), somebody always does it, or that is how
    it is ("The kitchen light is off"). It informs the house, and does not ask for anything."""
    text = re.sub(r"^(?:yesterday|today|earlier|and|but|so) ", "", " ".join(words))
    if not re.search(DEVICE, text):
        return False
    # The subject is one word, or two with "my": "Mum", "somebody", "my brother".
    did = re.match(r"(?:my )?(\w+) (?:just |already |also |has |have |had )*(opened|closed|turned|switched|put|started|stopped|left) ", text)
    if did and not re.fullmatch(DEVICE, did[1]) and base(did[1]) not in CONTROL | {"leave", "keep", "make", "get", "want", "have", "please"}:
        return True
    return bool(re.match(r"(?:i|we|he|she|they) (?:always|usually|often|sometimes|never) ", text)
                or re.fullmatch(rf"(?:the|my|this|that) (?:kitchen |living room |front )?{DEVICE} (?:is|are) {STATE}", text))


def comfort_need(words):
    """The room or the speaker is too hot or cold: "the room is so hott" -> heat_down.

    "Not" reverses it: "it's not cold in here" -> heat_down (our group's decision).
    "Not too cold" means the temperature is fine -> forbid (change nothing).
    """
    text = " ".join(words)
    if re.search(r"\b(?:outside|weather|today|tomorrow)\b", text):
        return None
    if not re.search(r"\b(?:room|house|kitchen|place|here|im|i am|its (?:not|too|so+|very|really)|it isnt)\b", text):
        return None
    # ho+t+ also accepts stretched spellings such as "hott" and "hoooot".
    found = re.search(r"\b(?P<hot>ho+t+|boiling|warm)\b|\b(?:co+ld+|freezing|chilly)\b", text)
    if not found:
        return None
    before = text[:found.start()].split()[-3:]
    if NEGATORS & set(before):
        if {"too", "so", "very", "that"} & set(before):
            return "forbid"
        return "heat_up" if found["hot"] else "heat_down"
    if found[0] == "warm" and not {"too", "so"} & set(before):
        return None  # "warm" alone is usually pleasant
    return "heat_down" if found["hot"] else "heat_up"


def is_other_request(text):
    """A question or command that is not about our house: "What is the best recipe?"."""
    words = [word for word in re.findall(r"[a-z]+", text) if word != "please"]
    return bool(words) and (words[0] in OTHER_COMMANDS or bool(
        re.match(r"(?:what(?! an?\b)|whats|how|who|where|when|can|could)\b", " ".join(words)))) and not re.search(DEVICE, text)


# ---------- semantics: sentiment ----------
def polarity(words):
    """Add up emotion words. A negator up to three words before one reverses it."""
    text = LIKE_AS_VERB.sub(r"\1 love", " ".join(words)).replace("good night", "")
    words, total = text.split(), 0
    for position, word in enumerate(words):
        value = (word in POSITIVE) - (word in NEGATIVE)
        negated = NEGATORS & set(words[max(0, position - 3):position])
        # "couldn't be happier" is very happy: a negated comparative is not reversed.
        if value and negated and word not in COMPARATIVES:
            value = -value
        total += value
    return total


def sentiment_of(text, parts, problem):
    """Returns (sentiment, reason), or (None, None) when no rule applies."""
    lowered = re.sub(r"['’]", "", text.lower())
    if re.search(r"\bfor \w+ sake\b|\byou dare\b|\bon earth\b|\boh no\b", lowered):
        return "negative", "Emphatic expression of annoyance or alarm"
    opening = parts[0][:2]
    trouble = re.search(r"\b(?:again|another|broken|stuck)\b", lowered)
    if trouble and problem and POSITIVE & set(opening) and len(parts) > 1 and "but" not in lowered.split():
        return "negative", "Irony: a positive opening followed by a problem"
    if problem and re.search(r"\b(?:again|keeps?|always|never|times)\b", lowered):
        return "negative", "A problem that repeats"

    # In "tell me a good joke", "good" describes a wish and not the speaker's feeling.
    if is_other_request(lowered):
        return None, None
    contrast = re.split(r"\bbut\b", lowered)
    scored = [word for part in clauses(contrast[-1]) for word in part]
    total, reason = polarity(scored), "Emotion words, with negation taken into account"
    if len(contrast) > 1 and total:
        reason = 'Contrast: the part after "but" counts'
    elif len(contrast) > 1:
        total = polarity([word for part in parts for word in part])
    if total:
        return ("positive" if total > 0 else "negative"), reason
    return None, None


# ---------- everything together ----------
def analyse(text):
    """Returns act, intent and sentiment (None = no rule applies), and the reasons."""
    parts = clauses(text)
    result = {"act": None, "intent": None, "sentiment": None, "reasons": []}
    if not parts:
        return result
    plain = " ".join(word for part in parts for word in part)
    device_mentioned = bool(re.search(DEVICE, plain))

    def decide(act, intent, reason):
        result.update(act=act, intent=intent)
        result["reasons"].append(reason)

    contradicted = "i asked you" in plain  # "I asked for the lights, not the oven!"
    forbidden = [] if contradicted else [part for part in parts if is_prohibition(part)]
    problem = not forbidden and any(is_problem(part, device_mentioned) for part in parts)
    requests = [found for part in parts if part not in forbidden and (found := request_in(part))]
    asks = any(is_question(" ".join(part)) for part in parts)
    sentiment, sentiment_reason = sentiment_of(text, parts, problem)

    if asks:
        decide("question", "ask_state", "Question about the state of the house")
    elif requests:
        reason = "Two negatives make a request" if is_reminder(plain) else "Command: an action verb with a device and no subject"
        decide("request", requests[-1], reason)
    elif forbidden:
        decide("prohibition", "forbid", f'Prohibition: "{" ".join(forbidden[0])}"')
    elif not problem and (need := next(filter(None, map(comfort_need, parts)), None)):
        decide("hint", need, {
            "heat_up": "Hint: it should be warmer", "heat_down": "Hint: it should be cooler",
            "forbid": "The temperature is fine as it is"}[need])
    elif not problem and any(map(is_event, parts)):
        decide("problem", "report_problem", "A device is the subject of a past event, so this is not a command")
    elif problem:
        decide("problem", "report_problem", "A device is the subject of something going wrong")
    elif any(map(is_statement, parts)):
        decide("other", "unrelated", "A statement about the house, not a command")
    elif sentiment:
        if sentiment == "negative" and device_mentioned:
            decide("feedback", "report_problem", "Negative opinion about a device")
        elif sentiment == "positive" and re.search(rf"{DEVICE}|\b(?:house|kitchen|room|you|youre|this|that|thats|it|its|here|now|job|work|done|im)\b", plain):
            decide("feedback", "praise", "Positive opinion and no request")

    if sentiment:
        result["sentiment"] = sentiment
        result["reasons"].append(sentiment_reason)
    return result

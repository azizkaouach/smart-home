# Team guide

For the four group members. Any of us can be asked about any part, so everyone
should read all of this. Installation is in `README.md`.

## Who owns what

| Part | Owner |
|---|---|
| Data, dialogue acts, sentiment | _name_ |
| Reference resolution, syntactic ambiguity | _name_ |
| Speech and noise tests | _name_ |
| Website and dashboard | _name_ |

Dates: report and code **16 January 2027**, presentation **20 January 2027**.
Grade: 70% linguistics, 30% NLP.

## The plan

```
voice -> Whisper -> text --+
typed text ----------------+-> classifier -> linguistic rules -> action -> house
```

The classifier guesses first, then our rules check and correct it. The ON/OFF
switch skips the rules, so we can compare the two fairly on the same sentences.

Alternatives we considered:
- *Rules as extra classifier inputs:* harder to see why it decided something.
- *Rules first, classifier as backup:* the project becomes mostly hand-written rules.

Requirements chosen from the guidelines (three linguistic areas):

| Area | Requirement | Example |
|---|---|---|
| Phonetics & Phonology 7 | Minimal pairs in noise | on / off |
| Morphology & Syntax 3 | Syntactic ambiguity | "Turn off the oven and the lights in ten minutes" |
| Morphology & Syntax 4 | A fix for that ambiguity | Use the home's state, or ask |
| Semantics & Pragmatics 4 | Reference resolution | "The oven is on. Turn **it** off." |
| Semantics & Pragmatics 8 | Dialogue-act tagger | "Can you open the window?" is a request |

## Step 1: how the page works

What happens when you type "It's too hot, open the window":

1. `static/app.js` sends the sentence to Python (`POST /api/command`).
2. `app.py` gives it to `interpret()` in `assistant.py`.
3. The classifier answers "window_open, 98% sure". The linguistic rules check it and
   agree, and it becomes `device: window, action: open`.
4. `house.py` checks that the action is allowed and changes the state.
5. Python sends back a reply and the new state.
6. `static/house3d.js` turns the window panes around their hinges.

Clicking the 3D window skips steps 2 and 3, because no language is involved.

**Why Python keeps the state:** the chat, the buttons and the 3D view all show
the same house, so they cannot disagree.

**How things move:** each object has a current value and a goal. On every frame
it moves part of the way to the goal, which makes it start fast and slow down.

**How clicks work:** a straight line (a *ray*) goes from the camera through the
mouse position. The first object it touches is the one you clicked.

## Try this: same words, different meanings

These contain almost the same words but mean different things, which is the problem
our project studies. The classifier now gets them right because similar sentences
are in the training data. Then try your own versions and note which ones fail.

| Sentence | What the speaker means | What should happen |
|---|---|---|
| Can you open the window? | Request | It opens |
| Is the window open? | Question | It answers |
| The window won't open! | Complaint | It acknowledges the problem and asks a follow-up |
| Don't open the window | Prohibition | Nothing opens |

"Can you open the window?" has the form of a question about ability but is used
as a request. This is called an **indirect speech act** (Searle, 1975). Read the
source and check it against your course notes before using it in the report.

## Practice: change something yourselves

1. In `house.py`, change the starting temperature.
2. In `assistant.py`, change `MINIMUM_CONFIDENCE` to 0.8. Which sentences does the
   house now question?
3. In `static/house3d.js`, change the colour of the sofa.
4. Add two sentences to `data/training.csv`, restart, and see what changes.

## Likely exam questions

- What happens between typing a sentence and the window opening?
- Why does the keyword baseline open the window for "Don't open the window"?
- Why does `house.py` know nothing about language?
- Why must the thermostat rise by exactly 2°C? (The guidelines require it.)

## Step 2: the data

`data/training.csv` teaches the classifiers. `data/test.csv` judges them. Testing on
sentences the model has already seen would measure memory, not understanding.

What we still have to do ourselves:
1. Verify the sentences, starting with `data/test.csv` (146 rows, about 37 each),
   using `data/LABELLING_GUIDE.md`.
2. Discuss the hard cases in that guide. They are ready-made examples for the
   linguistic analysis.

More likely exam questions:
- Where does each sentence come from, and how did you check it?
- What is the weakness of testing on AI-generated sentences?
- What is the difference between a conventional request and a hint?
- Why must we not look at the test sentences when writing rules?

## Step 2: the classifiers

**From sentence to answer**
1. *Normalization:* small letters, no punctuation. "Don't open it!" becomes "dont open it".
2. *TF-IDF:* the sentence becomes a list of numbers, one per known piece of text. A
   piece counts more if it is rare in the other sentences.
3. *Logistic Regression:* has learned how strongly each piece points to each label.
   It gives a probability for every intent, and we take the highest.

**Choices we must be able to defend**

| Choice | Reason |
|---|---|
| Pairs of words | "turn off" and "turn on" differ only in the second word |
| Pieces of 2-4 letters | "windwo" still shares pieces with "window", so typos work |
| We keep "stop words" | Removing *on, off, not* would destroy the meaning |
| No lemmatization | We did not test it. Letter pieces already link *close, closed, closing* |
| Ask below 40% confidence | On training data: 88% of sentences answered, 77% of those correct |

`compare_models.py` chose the version. Average macro-F1 in 5-fold cross-validation:

| Best setting of each version | Intent | Sentiment |
|---|---|---|
| Bag of words | 0.563 | 0.530 |
| TF-IDF, words | 0.568 | 0.574 |
| TF-IDF, words + letter pieces | **0.625** | **0.676** |

**What the first test shows** (`results/classifier_summary.txt`)

| Challenge | Keywords | Classifier | Sentences |
|---|---|---|---|
| Typos | 22% | 89% | 9 |
| Keyword traps | 22% | 61% | 18 |
| Negation | 0% | 42% | 12 |
| Indirect requests | 0% | 23% | 26 |

- Letter pieces are a likely reason typos work well.
- Negation is a clear weakness: "Under no circumstances open the window" gives
  `window_open`, 89% sure. The model adds up words. It does not know that "no"
  reverses the rest.
- Indirect requests are the hardest. "The doorbell just rang" shares almost no words
  with "open the door", so understanding it needs knowledge about the world.
- Emotional sentences are often missed: 52% of negative and 26% of positive ones found.

These are what the linguistic rules of step 3 must improve. **Take ideas for rules from
the training sentences and from grammar, not from the test sentences.**

More likely exam questions:
- What does TF-IDF measure, and why is it better than counting words?
- Why is 76% correct for sentiment less impressive than it sounds?
  (Always answering "neutral" already gives 64%.)
- Why macro-F1?
- What is the difference between `compare_models.py` and `evaluate.py`?

## Step 3: the linguistic rules (`rules.py`)

The classifier counts pieces of text. The rules look at grammar: which word is
negated, who the subject is, and what kind of sentence it is.

### Dialogue acts

| Act | How the rule recognises it | Example | House |
|---|---|---|---|
| Question | Starts with *is, did, what...* and names a device, or contains *know if* | Is the front door shut? | Answers |
| Request | After polite openers are removed, a verb comes first (an imperative has no subject) | Would you mind closing the door? | Acts |
| Prohibition | A negator closely followed by an action verb, or *leave/keep* + device + state | Keep the door shut. | Changes nothing |
| Problem | The **device is the subject** of something going wrong | The window won't open! | Apologises and asks |
| Feedback | An opinion without a request | The oven works brilliantly. | Thanks, or apologises |

**Best example for the presentation:** both sentences contain a negation and "open".
- "**Don't** open the window": no subject, so it is a command not to act.
- "The window **doesn't** open": the window is the subject, so it is a problem.

**A bug we found by using the site:** "the oven made the room so hott!!!" turned the
oven *on*. The classifier saw "oven" and "hot", and no rule asked whether the
sentence was a command. Two rules now handle this:
- *Event:* a device as subject + a past-tense verb describes what happened. "The door
  opened by itself" is not an order to open the door.
- *Comfort:* the room or the speaker is too hot or cold, so the thermostat changes.
  Stretched spellings such as "hott" and "hoooot" are accepted.

**Our decision: "not" reverses a temperature word.**

| Sentence | House | Why |
|---|---|---|
| It's not cold in here | Heating down | We read it as "it is rather warm" |
| It's not hot in here | Heating up | The same rule, the other way round |
| It's not **too** cold in here | Nothing | It says the temperature is acceptable |

This can be debated. "Not cold" is not the exact opposite of "cold": it can also mean
"just right". Saying less than you mean is called *litotes* or understatement. Be
ready to defend our choice.

**"Not" does not always forbid:**
- "Why don't you open the window?" is a suggestion.
- "Don't forget to close the window" is a request: *not* + *forget* = remember.

### Sentiment

| Phenomenon | Rule | Example |
|---|---|---|
| Negation | A negator up to three words before reverses the emotion word | not bad = positive |
| Negated comparative | Not reversed | I couldn't be happier = positive |
| Contrast | The part after "but" counts | Nice, but the oven is terrible = negative |
| Irony | Positive opening followed by a problem | Oh great, the lights are off again = negative |
| Repeated problem | Problem + *again, keeps, never* | The door is stuck again = negative |

### Before and after

Test sentences, intent, % correct:

| Challenge | Classifier | + rules | Sentences |
|---|---|---|---|
| Negation | 42% | 100% | 12 |
| Keyword traps | 61% | 89% | 18 |
| Contrast | 67% | 83% | 6 |
| Indirect requests | 23% | 23% | 26 |

The rules fixed 19 intents and broke 4. For sentiment they fixed 15 and broke 2.

**Errors to discuss in the report (do not fix them):**
- "Movie's over and it was brilliant, **lights back on** please!" becomes praise. The
  rule sees "brilliant" but not the command, because "back" stands in between.
- "The app is nice, but the heating is **hopeless**" becomes positive. "Hopeless" is
  not in our emotion dictionary.
- "Great, I've always dreamed of living in a sauna" becomes positive. There is no
  problem word. Understanding this irony needs knowledge about the world.
- Indirect requests do not improve. Grammar cannot tell you that a doorbell means
  someone is waiting.

### How far can we trust the results?

- The same AI wrote the rules, the training sentences and most of the test sentences.
- **The test was not completely blind for negation.** Its errors with "under no
  circumstances" and "I'd rather you didn't" had been seen before the rules were
  written, and both are now covered. Both are standard English constructions, but
  the 100% is probably too optimistic.
- On the 38 sentences written by people, the rules changed nothing (89%). They
  contain almost no negation, so they cannot show whether the rules help.
- Each challenge group is small: one sentence more or less changes it by 4 to 17 points.

Honest way to say it: "On our test set, the rules helped with negation and keyword
traps, did not help with indirect requests, and still need testing on real speech."

### Our job now

1. Read `rules.py` and try to break each rule with your own sentences.
2. Run `.venv\Scripts\python develop_rules.py` to see what the rules change in the training data.
3. Change or add at least one rule yourselves, add a test in `tests/test_rules.py`, and
   write it in `AI_LOG.md`.

A known gap to start with: "The window is never to be opened" is read as a problem,
although it is a prohibition. Which grammatical structure should the rule look for?

More likely exam questions:
- Why does the subject matter for "don't open" and "doesn't open"?
- Why did we not fix the errors we found in the test set?
- Which sentences did the rules make worse, and why?
- What can the classifier do that the rules cannot?

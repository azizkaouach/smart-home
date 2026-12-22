# Team guide

For the four group members. Any of us can be asked about any part, so everyone
should read all of this. Installation is in `README.md`.

## Who owns what

| Part | Owner |
|---|---|
| Survey, dialogue acts, sentiment | _name_ |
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
3. `interpret()` finds the words "open" and "window", and returns
   `device: window, action: open`.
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

## Try this: where keywords fail

Type these and write down what happens. They contain almost the same words but
mean different things, which is the problem our project studies.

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
2. In `assistant.py`, make "stuffy" lower the thermostat.
3. In `static/house3d.js`, change the colour of the sofa.
4. Add a test for number 2 in `tests/test_house.py`, then run the tests.

## Likely exam questions

- What happens between typing a sentence and the window opening?
- Why does the placeholder open the window for "Don't open the window"?
- Why does `house.py` know nothing about language?
- Why must the thermostat rise by exactly 2°C? (The guidelines require it.)

## Decisions for step 2

- Which intents do we need? (open window, raise heat, report a problem...)
- What will the survey ask, and who will answer it? Aim for about 30 people.
- Keep some *people* completely out of the training data, not just some
  sentences. Otherwise the test is too easy.

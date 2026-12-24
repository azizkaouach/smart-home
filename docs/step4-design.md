# Step 4 design: "it" and ambiguous commands

Approved by Louay on 24 December 2026, and built on the same day. Aziz and the others: read it, and
say what you would change.

**What changed while building:**
- We were revising for exams, so a separate AI agent wrote the 40 test dialogues, and another one
  checked them. The AI that wrote the rules did not see them. Our own dialogues go into
  `data/dialogues_group.csv`.
- The grammar only accepts commands, so it runs on every sentence. A command next to a complaint
  is carried out: "The oven is still on. Turn it off."
- The memory also keeps what the house just did: "It's stuffy in here", then "Close it".
- An answer can also name the device: "the door" instead of "2".
- A reading that contradicts itself is dropped: "Turn it on, then turn it off in 20 minutes".
- If a part of a command cannot be read ("at six", "in the bedroom"), the house says so and does
  nothing. The plan was to act anyway.
- A waiting action can be cancelled: "Cancel that", "Don't turn off the oven".
- "Them" can also be devices from different sentences.

## Why

Today a sentence can only cause one action, and nothing is remembered between sentences.

| Sentence | Today |
|---|---|
| Close the window and open the door | Opens the window |
| "Is the oven on?" then "Turn it on" | Turns on the lights |
| Turn off the oven and the lights in ten minutes | Turns off only the oven, now |

This step covers three of our five requirements: syntactic ambiguity (Morphology &
Syntax 3), a fix for it (Morphology & Syntax 4) and reference resolution (Semantics &
Pragmatics 4).

## Approaches

| Approach | For | Against |
|---|---|---|
| More regex rules | No new library | Cannot show two readings |
| **Small grammar with NLTK (chosen)** | An ambiguous sentence gives two trees, which we can show in the report | Only covers commands we write rules for |
| Ready-made parser (spaCy) | Covers more sentences | Normally gives one tree, and is harder to explain |

## Part 1: ambiguous commands (`grammar.py`)

The rules of step 3 run first. A question, a prohibition or a problem is handled as
today. Any other sentence goes to the grammar.

1. **Parse.** The grammar gives one tree for each reading.
2. **Translate.** Each tree becomes a list of actions, such as *oven off now, lights off
   in 10 minutes*. This list is also what makes "and" and "except" work.
3. **Drop impossible readings.** The oven is in the kitchen. The window and the door are
   in the living room. A reading with an oven in the living room is removed.
4. **Try the readings** that are left on a copy of the house. If they all give the same
   result, now and after the waiting time, act. Otherwise ask.
5. **No tree?** The assistant does what it does today.

A trial version of the grammar gave these numbers of trees:

| Sentence | Trees | What the house should do |
|---|---|---|
| Close the window and open the door | 1 | Both actions |
| Turn off the oven and the lights in ten minutes | 2 | Ask: does the oven wait too? If the oven is already off, just act |
| Turn the oven and the lights off in ten minutes | 1 | Both wait. After "off", the time can only belong to the whole command |
| Turn off the lights and the oven in the kitchen | 2 | Ask: all the lights, or only the kitchen light? |
| Turn off the oven and the lights in the kitchen | 2 | Act: both readings mean the oven and the kitchen light |
| Turn off the oven and the lights in the living room | 2 | Act: one reading is impossible |

This is called **attachment ambiguity**: the words are clear, but "in ten minutes" can
belong to the last device or to the whole command. *Check this term in the course notes.*

**How it asks.** It lists the readings: "Do you mean: 1. the oven now, the lights in 10
minutes, or 2. both in 10 minutes?" The answer can be "1", "the first", "2" or "the
second". Any other sentence cancels the question and is treated as a new one.

**Waiting.** The house gets a list of waiting actions, shown on the page. A "+10 minutes"
button moves the time forward for the demo. Real time does nothing. Only "in ... minutes"
is understood, not "at six" or "later".

## Part 2: what "it" means (`context.py`)

The assistant remembers the devices and rooms in the last three sentences, and in its own
questions. The memory is only used when the linguistic rules are on.

| Word | Refers to |
|---|---|
| it | The most recent single device that **fits the verb** |
| them | The most recent plural: "the lights", or several devices named together |

- **Fits the verb:** the window and the door can be opened and closed, the lights and the
  oven turned on and off, the heating turned up and down.
- **Two devices fit** and were named in the same sentence: ask which one.
- **Nothing in memory fits:** if only one device in the house fits the verb, use it.
  "Turn it up" can only be the heating. Otherwise ask.
- **"It" that refers to nothing:** "It's cold in here" is not a command with "it" as
  object, so the memory is not used.

Because the assistant's questions are remembered, this also works: "The lights keep
turning off" - "What would you like me to do about the lights?" - "Turn **them** on."

## Part 3: how we measure it

`data/dialogues_group.csv` has 40 empty rows, ten for each of us: D1-D10, D11-D20, D21-D30 and
D31-D40. Each ten has the same mix of types. Agree on who takes which.

**Order of work, so that the test is fair:**
1. Each member writes ten dialogues, without looking at `data/dialogues.csv`.
2. Another member checks each one without looking at the expected answer first. If you
   disagree, discuss it and note it: disagreement about meaning is a result for the report.
3. Do not change a rule because of a dialogue.
4. Run `.venv\Scripts\python evaluate_dialogues.py data/dialogues_group.csv` once, and report what
   it prints.

Do not reuse the sentences of this document: the rules are built with them.

**What we compare**, on the same dialogues: rules off, rules of step 3 only, and rules with
step 4. For "it" and "them" also a simple version that always takes the last device named.
We count correct results, wrong actions and unnecessary questions, for each type.
The results on `data/test.csv` must not get worse.

### How to fill in a row

| Column | What to write |
|---|---|
| `id`, `type` | Already filled in. Do not change them |
| `author` | Your initials |
| `start` | What differs from a fresh house. Empty = fresh house |
| `said_before` | Earlier sentences, separated by a vertical bar. Can be empty |
| `sentence` | The sentence we test |
| `expected` | What this sentence should change, or `nothing`, or `ask` |
| `checked_by` | Initials of the member who checked it |
| `note` | Anything worth discussing |

A fresh house has both lights on, the window and the door closed, the oven off and the
thermostat at 20.

Write states like this, separated by semicolons: `oven=off; kitchen light=on; lights=off;
window=open; door=closed; thermostat=22`. `lights` means both lights. For a waiting action
add the time: `lights=off in 10`. If the sentence cancels what was waiting, write `cancel`. Everything you do not list must stay as it was.

Two examples:

| type | start | said_before | sentence | expected |
|---|---|---|---|---|
| it | | Is the oven on? | Turn it on | oven=on |
| time | oven=on | | Turn off the oven and the lights in ten minutes | ask |

| `type` | Write a dialogue where | Rows |
|---|---|---|
| `and` | One sentence asks for two things | 4 |
| `except` | One thing is left out | 4 |
| `place` | A room comes after two devices | 8 |
| `time` | "in ... minutes" comes after two devices or two commands | 8 |
| `it` | "it" is a device named before | 8 |
| `them` | "them" is several things named before | 4 |
| `no_reference` | "it" does not refer to a device | 4 |

Write what you would really say, even if you think the assistant will fail. Vary the start:
the same sentence can need a question in one house and not in another.

Edit the file in VS Code, or in Google Sheets and download it as CSV. Excel may save it
with semicolons between the columns, which our scripts cannot read.

## What it will not do

- "The window is never to be opened" stays unfixed: it is the exercise in `TEAM_GUIDE.md`.
- Sentences outside the grammar are not improved. For example, "Turn off the oven at six"
  is not understood. This is a limitation to discuss in the report.
- "It" for something clicked in the 3D house, and "the other one", are not handled.
- With about 40 dialogues, one more or less changes a group of 4 by 25 points. Report the
  number of sentences, not only percentages.

## Building order

1. `house.py`: several actions, the waiting list, the "+10 minutes" button
2. `grammar.py`: the grammar, trees to actions, tests
3. `context.py`: the memory, "it" and "them", tests
4. `assistant.py` and `app.py`: connect the parts, compare readings, ask
5. The evaluation script, then the results in `README.md` and explanations in `TEAM_GUIDE.md`

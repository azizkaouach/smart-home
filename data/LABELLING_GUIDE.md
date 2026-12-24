# Labelling guide

## Files

| File | Use |
|---|---|
| `training.csv` | 523 sentences. Teaches the classifiers. |
| `test.csv` | 146 different sentences. Only for measuring the final results. |
| `dialogues.csv` | 40 test dialogues for step 4, written by one AI agent and checked by another. |
| `dialogues_group.csv` | 40 empty rows for our own dialogues. How to fill them in: `docs/step4-design.md` |
| `test_acts.csv` | The dialogue act of each sentence in `test.csv`, labelled by an AI agent. |
| `minimal_pairs.csv` | The sentences for the noise test. |
| `generated_original.txt` | The first AI-written training sentences, before corrections. Do not edit. |
| `build_training.py` | Shows how the first version of `training.csv` was made. Already run. |

## Who checked the sentences

`checked_by = AI` means Claude reviewed the row. **It does not mean that one of us
did.** The guidelines require the group to verify AI-generated datasets. When you
have checked a row yourself, replace `AI` with your initials, and only then.

If time is short, start with `test.csv`: every result in the report depends on it.
After editing, run `.venv\Scripts\python -m pytest` to find invalid labels.

Corrections made in the AI review of the training sentences:

| Sentence | Change | Reason |
|---|---|---|
| "what time does the train were on arrive at the next station" | Deleted | Broken sentence |
| "send mail to sil for cap" | Deleted | Broken sentence |
| "alexa please turn on the lights" | Deleted | Another assistant's wake word, otherwise a repeat |
| "I've just come in and my hands are full." | Deleted | Could mean open *or* close the door |
| "I told you three times to close the door." | `report_problem` to `door_close`, hint | It still asks for the door to be closed |
| "Were you born in a barn?" | neutral to negative | The idiom is a reproach |
| "Oh no, dinner is burnt again!" | Rewritten as "Oh no, the chicken is burning!" | The first version was a complaint, not a request |
| "Could be cosier! Make it a little warmer, please, you star." | Rewritten | Did not sound natural |

## Intent: what should the house do?

| Intent | Meaning |
|---|---|
| `lights_on` `lights_off` | Switch lights |
| `window_open` `window_close` | Move the window |
| `door_open` `door_close` | Move the door |
| `oven_on` `oven_off` | Switch the oven |
| `heat_up` `heat_down` | Thermostat +2 or -2 |
| `ask_state` | Wants information about the house |
| `report_problem` | Says something is wrong |
| `forbid` | Wants something *not* to happen, or to stay as it is |
| `praise` | Says something is good, with no request |
| `unrelated` | Not about our house |

If a sentence gives a feeling **and** names an action, the action wins:
"It's too hot, open the window" is `window_open`.

## Request type: how is the request made?

Only for the ten device intents. Leave it empty for the others.

| Type | Meaning | Example |
|---|---|---|
| `direct` | States the action or the wish | "Open the window." / "I want it warmer." |
| `conventional` | A question form that everyone uses as a request | "Can you open the window?" |
| `hint` | The action is not mentioned | "It's stuffy in here." |

## Sentiment: which emotion is expressed?

- `negative`: anger, worry, dislike or complaint ("This is annoying")
- `positive`: pleasure, thanks beyond simple politeness, or praise
- `neutral`: everything else

"Please" alone is neutral. **"It's freezing in here" is neutral** in this version:
it describes a temperature and has no emotion word. We could also argue that it
is negative. Decide as a group, then apply the same rule to every row.

## The `challenge` column in `test.csv`

It names the linguistic difficulty, so we can report results for each one.

| Challenge | Example |
|---|---|
| `indirect` | "The carpet by the sill is getting wet." |
| `keyword_trap` | "Is the window open or shut?" (command words, but not a command) |
| `negation` | "I'd rather you didn't open the door." |
| `contrast` | "The app is nice, but the heating is hopeless." |
| `irony` | "Great, I've always dreamed of living in a sauna." |
| `idiom` | "It's brass monkeys in here." |
| `typo` | "opne the windwo pls" |

**Never write a rule by looking at `test.csv`.** Get ideas from `training.csv`.
Otherwise the final score is no longer fair.

Some groups are small (three `irony` and three `idiom` sentences). For those, show
the examples instead of a percentage.

## Hard cases to decide together

- "Something is burning in the kitchen": now `oven_off`. Also possible: `window_open`, `report_problem`.
- "It smells like burnt toast in here": now `window_open`. Also possible: `report_problem`.
- "Fantastic, another cold night with broken heating": positive words, negative meaning (irony).
- "Were you born in a barn?": an idiom that asks someone to close the door.
- "Can you not open the window?": prohibition, or a question about ability?

## Known weaknesses, for the report

- **The same AI wrote the generated training and test sentences**, so the test may
  be easier than real speech. Always report the `massive` part (38 sentences
  written by people) and the `generated` part (108) separately. The `massive` part
  only covers lights, unrelated requests and one question.
- All `unrelated` and `lights_off` training sentences come from MASSIVE. All window, door,
  oven and heating sentences are AI-generated. The model could learn the
  *writing style* of a source instead of its meaning.
- MASSIVE has no capitals or punctuation, and the generated sentences do. We must
  remove both from all sentences before training.
- MASSIVE has no sentiment labels. We set all its sentences to `neutral`, so check them.
- Generated sentences may be cleaner and more alike than real speech.

## Source to cite

FitzGerald et al. (2022), *MASSIVE: A 1M-Example Multilingual Natural Language
Understanding Dataset with 51 Typologically-Diverse Languages*. Licence CC BY 4.0.
https://huggingface.co/datasets/AmazonScience/massive

`test.csv` uses the MASSIVE test split and `training.csv` the training split. One
test label was corrected: "did i leave the light on in the garage" is a question,
not a request to switch the light off.

Our changes: selected some English sentences, removed the wake word "olly",
deleted broken rows, renamed the labels and corrected two of them (both in `build_training.py`).

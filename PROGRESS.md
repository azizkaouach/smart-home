# Progress

The current state of the project, for group members and for any AI agent that works
on this repo. **Read this first. Update it in the same commit as your work.**

Last updated: 24 December 2026

## Deadlines and grading

- Report (10 pages, PDF) and code: **Saturday 16 January 2027**
- Presentation and demo: **Wednesday 20 January 2027**, 15 minutes + 3-5 of questions
- Linguistics 70%, NLP 30%. Any member can be asked about any part.

## Where we are

| What the guidelines require | State | Where |
|---|---|---|
| Simulated home: lights, thermostat, door, window, oven | Done | `house.py`, `static/house3d.js` |
| Written input | Done | `app.py`, `static/app.js` |
| Intent detection, including indirect requests | Works, weak on indirect requests (23% on the test set) | `classifier.py`, `rules.py` |
| Sentiment: positive, neutral, negative | Done | `classifier.py`, `rules.py` |
| Acknowledge a complaint and ask a follow-up | Done. The answer to the follow-up is not linked to the question | `assistant.py` |
| **Spoken input** | **Not started, mandatory** | |
| **Feedback dashboard**, grouped by sentiment | **Not started, mandatory.** Feedback is not stored anywhere yet | |
| Compare approaches on held-out examples | Done for keywords, classifier, classifier + rules. An LLM comparison is optional | `evaluate.py`, `results/` |
| Report, slides, AI-use declaration | Not started (notes in `AI_LOG.md`) | |

The five linguistic requirements chosen in `TEAM_GUIDE.md`. Each one needs a working
component **and** a measurement:

| Requirement | Built | Measured |
|---|---|---|
| Phonetics & Phonology 7: minimal pairs in noise | No | No |
| Morphology & Syntax 3: syntactic ambiguity | Designed, not built | No |
| Morphology & Syntax 4: a fix for the ambiguity | Designed, not built | No |
| Semantics & Pragmatics 4: reference resolution | Designed, not built | No |
| Semantics & Pragmatics 8: dialogue-act tagger | Yes, `rules.py` | Only indirectly, through intent. `test.csv` has no dialogue-act labels |

## Checked on 24 December 2026

Python 3.13, scikit-learn 1.10.0: all 72 tests pass, and `evaluate.py` gives exactly the
numbers in `README.md` (intent 62% -> 73%, sentiment 76% -> 85% with the rules).
The page itself was not opened in a browser during this check.

### Bugs found (not fixed yet)

Seen by typing into a fresh house, rules on:

| Sentence | What happens | Should happen |
|---|---|---|
| Close the window and open the door | **Opens the window** | Close the window, open the door |
| Turn off the oven and the lights | Only the oven goes off | Both go off |
| Turn off the lights and turn on the oven | Only the lights go off | Both actions |
| Turn off all the lights except the kitchen | **Turns off only the kitchen light** | The opposite |
| "Is the oven on?" then "Turn it on" | **Turns on the lights** | Turn on the oven |
| "The door is open" then "Close it" | **Closes the window** | Close the door |
| The window is never to be opened | Read as a problem | Prohibition (passive) |
| Turn off the oven and the lights in ten minutes | Acts now, ignores the time | Ask, or apply a reading |

Causes:
- `interpret()` returns one device and one action, so a sentence can never do two things.
- `clauses()` in `rules.py` does not split at "and". `command_in()` then takes the first
  device and looks for "open" before "close" anywhere in the clause.
- Nothing is remembered between sentences, so "it" is guessed by the classifier.

## What is left

Any order is possible except where noted.

1. **Reference resolution and syntactic ambiguity** (step 4). Covers three of the five
   linguistic requirements and most of the bugs above. The design is in
   `docs/step4-design.md`. **The group writes the 40 test dialogues first**, then the
   code is written.
2. **Feedback dashboard** (part of step 6). Mandatory, small, independent.
3. **Voice input** (step 5). Mandatory. The plan is Whisper.
4. **Minimal pairs in noise** (step 5). Needs 3, and recordings of our own voices.
5. **Dialogue-act labels** for the test set, to measure the tagger directly.
6. **LLM comparison** (optional). Needs an API key.
7. **Report and slides.** Needs the final results.

### Only the group can do this

- Write ten test dialogues each in a copy of `data/dialogues.csv`, before the step 4 rules
  exist. Keep the filled copy outside the repo until the rules are finished.
- Verify the sentences: all 146 test and 523 training rows are still `checked_by = AI`.
  Start with `data/test.csv`. Every result depends on it.
- Check the linguistic rules, and change or add at least one.
- Fill in the empty columns of `AI_LOG.md`, and the owners in `TEAM_GUIDE.md`.
- Record voices for the noise test.

### Demo-day risk

The 3D library loads from the internet when the page opens. Without a connection there
is no 3D house. Storing a copy of Three.js in the repo would remove the risk.

## Rules for anyone working here, human or AI

- **Never write or change a rule because of `data/test.csv`.** Use the training
  sentences and `develop_rules.py`. The errors listed in `TEAM_GUIDE.md` stay unfixed.
- **Whoever writes the step 4 rules must not read the filled dialogues.** AI agents: do
  not write dialogues, and do not open the filled file before the rules are finished.
- Never invent results, data or references. Only report what a script printed.
- Only a person may replace `AI` in `checked_by`.
- Keep the code simple enough for all four members to explain. Explain new parts in
  `TEAM_GUIDE.md`.
- Commit under the name of the group member who asked for the work, with no AI
  co-author line. AI help is recorded in `AI_LOG.md` instead, because the guidelines
  forbid hiding it. Add a row for each piece of work.
- Before committing: `python -m pytest`. After changing a model, a rule or data, also
  run `evaluate.py` and update the numbers in `README.md` and `TEAM_GUIDE.md`.

## History

| Date | Who | What |
|---|---|---|
| 22 Dec 2026 | Aziz | 3D house and page, dataset, classifiers, linguistic rules, first results |
| 24 Dec 2026 | Louay | Checked the repo against the guidelines, listed the bugs, created this file |
| 24 Dec 2026 | Louay | Approved the design of step 4, added the design document and the empty dialogue file |

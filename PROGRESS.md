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
| Spoken input | Done, with Whisper on the computer. **Not yet tried with a real microphone and our voices** | `speech.py`, `static/voice.js` |
| Intent detection, including indirect requests | Works, weak on indirect requests (23% on the test set) | `classifier.py`, `rules.py` |
| Sentiment: positive, neutral, negative | Done | `classifier.py`, `rules.py` |
| Acknowledge a complaint and ask a follow-up | Done. The answer ("turn them on") is understood | `assistant.py`, `context.py` |
| Feedback dashboard, grouped by sentiment | Done | `feedback.py`, the page |
| Compare approaches on held-out examples | Done. An LLM comparison is optional | `evaluate*.py`, `results/` |
| Report, slides, AI-use declaration | Not started (notes in `AI_LOG.md`, explanations in `TEAM_GUIDE.md`) | |

The five linguistic requirements chosen in `TEAM_GUIDE.md`. Each one needs a working
component **and** a measurement:

| Requirement | Built | Measured |
|---|---|---|
| Phonetics & Phonology 7: minimal pairs in noise | Yes, `speech.py` | Only with synthetic voices. **Our recordings are missing** |
| Morphology & Syntax 3: syntactic ambiguity | Yes, `grammar.py` | 13 of 16 dialogues about place and time |
| Morphology & Syntax 4: a fix for the ambiguity | Yes, `House.preview` and a question | The same dialogues |
| Semantics & Pragmatics 4: reference resolution | Yes, `context.py` | 10 of 12 dialogues with "it" and "them" |
| Semantics & Pragmatics 8: dialogue-act tagger | Yes, `rules.py`, `assistant.py` | 64% correct, macro-F1 0.67 (second run) |

All of these tests were written or labelled by AI agents. **None is checked by us yet.**

## Known limits

- The 8 failed dialogues in `results/dialogues_answers.csv`. They stay unfixed.
- "The window is never to be opened" is read as a problem. It is our exercise in `TEAM_GUIDE.md`.
- "At six", "for ten minutes" and unknown rooms are not understood. The house says so and does nothing.
- Sentences without a rule still follow the classifier, so an unusual statement can cause an action:
  "My door squeaks" opens the door.
- In loud noise, Whisper can be sure and wrong. The on/off check caught 2 of 4 opposite commands.

The bugs listed here on 24 December (two actions in one sentence, "except", "it") are fixed.

## What is left

1. **Our own part**, listed below. It decides how much the results are worth.
2. **Report and slides.**
3. **LLM comparison** (optional). Needs an API key.

### Only the group can do this

- **Try the page with a real microphone**, in the room of the presentation if possible.
- Write ten dialogues each in `data/dialogues_group.csv` (how: `docs/step4-design.md`), without
  looking at `data/dialogues.csv`. Then run
  `.venv\Scripts\python evaluate_dialogues.py data/dialogues_group.csv`.
- Record 20 sentences each on http://localhost:5000/record, then run
  `.venv\Scripts\python measure_noise.py recordings`.
- Verify the sentences and labels. Everything is still `AI`: `data/test.csv` first, then
  `data/test_acts.csv`, `data/dialogues.csv` and `data/training.csv`.
- Check the linguistic rules and terms, and change or add at least one rule.
- Fill in the empty columns of `AI_LOG.md`, and the owners in `TEAM_GUIDE.md`.

### Demo day

Start the app once with internet beforehand, so that the speech model is on the computer. After
that no internet is needed: Three.js is stored in the repo. The plan is in `TEAM_GUIDE.md`.

## Rules for anyone working here, human or AI

- **Never write or change a rule because of `data/test.csv`.** Use the training
  sentences and `develop_rules.py`. The errors listed in `TEAM_GUIDE.md` stay unfixed.
- **Do not use the hidden tests to improve rules.** Do not change a rule because of `data/dialogues.csv` or
  `data/test_acts.csv` either. If you do change a rule for another reason, run the tests again
  and report both results.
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
| 24 Dec 2026 | Louay | Step 4, voice input, dashboard, the new page for the demo, and hidden tests written by separate AI agents |

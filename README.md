# Context-Aware Smart-Home Assistant

A website with a 3D house that you control by speaking or typing what you want.

**Project question (draft):** Does adding linguistic knowledge help a smart-home
assistant understand indirect and ambiguous speech better than a word-based
classifier?

## Progress

| Step | Part | Status |
|---|---|---|
| 1 | 3D house, web page, typed commands | Done |
| 2a | 523 training and 146 test sentences | Built and reviewed by AI, **not yet verified by the group** |
| 2b | Intent and sentiment classifiers | Done, first results below |
| 3 | Linguistic rules, ON/OFF switch, reasoning panel | First version done, **the group must check the rules** |
| 4 | Reference resolution and syntactic ambiguity | Done, tested on 40 AI-written dialogues. **The group's own dialogues are missing** |
| 5 | Voice input and the noise test | Done. Noise test only tried with synthetic voices, **our recordings are missing** |
| 6 | Feedback dashboard, page for the live demo | Done |
| 7 | LLM comparison (optional), report, slides | Not started |

Two trained classifiers guess the intent and the sentiment. Linguistic rules then
check the guess and may correct it. The "Use linguistic rules" switch on the page
turns them off, so the two can be compared.

A small grammar then finds every reading of a command, and a memory finds what "it" means.
If two readings would have different results, the house asks.

Demo: with the switch off, "Please never switch the oven on" turns the oven on. The page has
ten prepared examples for the presentation.

## Install (once, Windows)

You need Python 3.12 or newer (tried with 3.14). Open PowerShell in this folder, then run:

```powershell
py -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

Download the speech model (about 145 MB, from Hugging Face). Without it, typing still works:

```powershell
.venv\Scripts\python speech.py
```

## Run

```powershell
.venv\Scripts\python app.py
```

Open http://localhost:5000. Press Ctrl+C in PowerShell to stop. Restarting
resets the house.

After the installation, no internet is needed. Speech is understood on the computer itself.

## Test

```powershell
.venv\Scripts\python -m pytest
```

## Files

| File | What it does |
|---|---|
| `app.py` | Web server: connects the page, the assistant and the house |
| `classifier.py` | Turns text into numbers and defines the models |
| `assistant.py` | Puts everything together: guess, rules, grammar, memory, reply |
| `rules.py` | The linguistic rules: dialogue acts, negation, sentiment |
| `grammar.py` | Syntax: every tree of a command, and what each one means |
| `context.py` | The memory: what "it" and "them" refer to |
| `speech.py` | Whisper, and the repair of words that sound alike |
| `feedback.py` | Stores positive and negative messages |
| `develop_rules.py` | What the rules change on the training data |
| `keyword_baseline.py` | The simple version we compare against |
| `compare_models.py` | How we chose the model, using training data only |
| `evaluate.py` | The final test |
| `evaluate_dialogues.py` | The test of step 4 |
| `evaluate_acts.py` | The test of the dialogue-act tagger |
| `measure_noise.py` | The minimal-pair test in noise |
| `synthetic_voices.ps1` | Makes synthetic voices to try the noise test |
| `results/` | Results of all tests |
| `house.py` | The state of the house and the allowed actions |
| `templates/` | The page, and the page for recording our voices |
| `static/app.js` | Conversation, analysis, devices, feedback |
| `static/demo.js` | The prepared examples: change them here |
| `static/tree.js`, `static/voice.js` | Draws the syntax trees; records the microphone |
| `static/vendor/` | Three.js, stored here so that the demo needs no internet |
| `static/house3d.js` | The 3D house |
| `static/style.css` | Colours and layout |
| `data/` | Training sentences, test sentences and labelling guide |
| `tests/` | Automatic checks for the house and the data |
| `PROGRESS.md` | What is done, known bugs, what is left. Read first |
| `docs/step4-design.md` | The design of step 4, and how to write test dialogues |
| `TEAM_GUIDE.md` | Explanations for group members |
| `AI_LOG.md` | Notes for the AI-use declaration |

## Results

First run on `data/test.csv`, 22 December 2026, **before the group verified the
sentences**. Run it again after any correction: `.venv\Scripts\python evaluate.py`

| Intent, % correct | Sentences | Keywords | Classifier | + rules |
|---|---|---|---|---|
| All | 146 | 33% | 62% | **73%** |
| MASSIVE (written by people) | 38 | 68% | 89% | 89% |
| AI-generated | 108 | 20% | 53% | **67%** |

| Sentiment | Always "neutral" | Classifier | + rules |
|---|---|---|---|
| % correct | 64% | 76% | **85%** |
| Macro-F1 | 0.26 | 0.61 | **0.79** |

| Out of 146 | Keywords | Classifier | + rules |
|---|---|---|---|
| Wrong actions | 23 | 19 | **7** |
| Asks instead | 0 | 30 | 25 |

Step 4, on 40 dialogues written by a separate AI agent that the author of the rules did not see
(`results/dialogues_summary.txt`):

| Correct, of 40 | Rules off | Step 3 | Always the last device | Step 4 |
|---|---|---|---|---|
| All | 11 | 7 | 8 | **32** |

Dialogue acts of the 146 test sentences (`results/acts_summary.txt`, second run):

| | Always "request" | Classifier | + rules |
|---|---|---|---|
| Correct | 39% | 63% | 64% |
| Macro-F1 | 0.08 | 0.52 | **0.67** |

Limits of these numbers: see "How far can we trust the results?" in `TEAM_GUIDE.md`.

Every answer is in `results/classifier_answers.csv`.

## Data

The sentences come from [MASSIVE](https://huggingface.co/datasets/AmazonScience/massive)
(FitzGerald et al., 2022, CC BY 4.0) and from AI-generated sentences. The `source`
column says which. The test set has 38 MASSIVE sentences written by people and 108
generated ones, so results are reported separately for each. Details and changes: `data/LABELLING_GUIDE.md`.

## Libraries

[Flask](https://flask.palletsprojects.com/) (server),
[Three.js](https://threejs.org/) 0.170.0 (3D),
[scikit-learn](https://scikit-learn.org/) (classifiers),
[NLTK](https://www.nltk.org/) (parser),
[faster-whisper](https://github.com/SYSTRAN/faster-whisper) with OpenAI's Whisper model `base.en` (speech),
[pytest](https://pytest.org/) (tests).
The 3D furniture is built from basic shapes in our code; no 3D models were imported.

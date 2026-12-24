# Context-Aware Smart-Home Assistant

A website with a 3D house that you control by typing what you want.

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
| 4 | Reference resolution and syntactic ambiguity | Designed (`docs/step4-design.md`), not built |
| 5 | Voice input and the noise test | Not started |
| 6 | Feedback dashboard, LLM comparison, final evaluation | Not started |

Two trained classifiers guess the intent and the sentiment. Linguistic rules then
check the guess and may correct it. The "Use linguistic rules" switch on the page
turns them off, so the two can be compared.

Demo: with the switch off, "Please never switch the oven on" turns the oven on.

## Install (once, Windows)

You need Python 3.12. Open PowerShell in this folder, then run:

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

## Run

```powershell
.venv\Scripts\python app.py
```

Open http://localhost:5000. Press Ctrl+C in PowerShell to stop. Restarting
resets the house.

The page downloads the Three.js 3D library when it opens, so the 3D view needs
internet. Without it, the chat and the device buttons still work.

## Test

```powershell
.venv\Scripts\python -m pytest
```

## Files

| File | What it does |
|---|---|
| `app.py` | Web server: connects the page, the assistant and the house |
| `classifier.py` | Turns text into numbers and defines the models |
| `assistant.py` | Uses the models to choose the action and the reply |
| `rules.py` | The linguistic rules |
| `develop_rules.py` | What the rules change on the training data |
| `keyword_baseline.py` | The simple version we compare against |
| `compare_models.py` | How we chose the model, using training data only |
| `evaluate.py` | The final test |
| `results/` | Results of the final test |
| `house.py` | The state of the house and the allowed actions |
| `templates/index.html` | The page structure |
| `static/app.js` | Chat, buttons, and requests to Python |
| `static/house3d.js` | The 3D house |
| `static/style.css` | Colours and layout |
| `data/` | Training sentences, test sentences and labelling guide |
| `tests/` | Automatic checks for the house and the data |
| `PROGRESS.md` | What is done, known bugs, what is left. Read first |
| `docs/step4-design.md` | The design of step 4, and how to write its test dialogues |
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
[pytest](https://pytest.org/) (tests).
The 3D furniture is built from basic shapes in our code; no 3D models were imported.

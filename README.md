# Context-Aware Smart-Home Assistant

A website with a 3D house that you control by typing what you want.

**Project question (draft):** Does adding linguistic knowledge help a smart-home
assistant understand indirect and ambiguous speech better than a word-based
classifier?

## Progress

| Step | Part | Status |
|---|---|---|
| 1 | 3D house, web page, typed commands | Done |
| 2 | Dataset, intent classifier, sentiment classifier | Not started |
| 3 | Dialogue-act rules and the "Linguistics ON/OFF" switch | Not started |
| 4 | Reference resolution and syntactic ambiguity | Not started |
| 5 | Voice input and the noise test | Not started |
| 6 | Feedback dashboard, LLM comparison, final evaluation | Not started |

**There is no NLP yet.** Sentences are currently handled by a simple keyword
placeholder in `assistant.py`. It opens the window when you say "Don't open the
window".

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
| `assistant.py` | Turns a sentence into a device and an action (placeholder) |
| `house.py` | The state of the house and the allowed actions |
| `templates/index.html` | The page structure |
| `static/app.js` | Chat, buttons, and requests to Python |
| `static/house3d.js` | The 3D house |
| `static/style.css` | Colours and layout |
| `tests/test_house.py` | Automatic checks |
| `TEAM_GUIDE.md` | Explanations for group members |
| `AI_LOG.md` | Notes for the AI-use declaration |

## Results

None yet. Only add results from experiments the group actually ran.

## Libraries

[Flask](https://flask.palletsprojects.com/) (server),
[Three.js](https://threejs.org/) 0.170.0 (3D),
[pytest](https://pytest.org/) (tests).
The 3D furniture is built from basic shapes in our code; no 3D models were imported.

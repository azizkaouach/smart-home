# AI-use log

Notes for the mandatory AI-use declaration. Fill in the last two columns
ourselves, honestly. The instructor may ask to see our prompts, so keep the chats.

**Tool used so far:** Claude (Claude Code, model Opus 5.6)

| Date | What we asked | What the AI produced | What we checked | What we changed or rejected |
|---|---|---|---|---|
| 2026-12-22 | An idea that stands out for the smart-home topic | Project question, five linguistic requirements, experiment plan, work split | _to fill in_ | _to fill in_ |
| 2026-12-22 | Questions before coding | A choice of languages, tools, way of working and LLM use. We chose English, Python with a simple page, step-by-step work, and an online LLM for comparison | _to fill in_ | _to fill in_ |
| 2026-12-22 | Start with the web page, with an interactive 3D house (the 3D house was our idea) | All the code for step 1, the tests, and the first version of these documents | _to fill in_ | _to fill in_ |
| 2026-12-22 | Use a public dataset and generated sentences instead of a large survey (our suggestion) | Checked what MASSIVE contains, wrote the generated sentences and first labels, the build script, a survey (later dropped) and the labelling guide | _to fill in_ | _to fill in_ |
| 2026-12-22 | Drop the survey to save time, generate the test sentences, and check the training sentences for us | Reviewed all training sentences (8 changes, listed in `data/LABELLING_GUIDE.md`), wrote 108 test sentences and selected 38 from MASSIVE | _to fill in_ | We rejected the suggested survey because it would take too long |
| 2026-12-22 | Build the classifiers | The intent and sentiment classifiers, model comparison, evaluation script and first results (measured by running `evaluate.py`) | _to fill in_ | _to fill in_ |
| 2026-12-22 | Write the linguistic rules (we asked the AI to do it instead of sending our own list) | `rules.py`, the ON/OFF switch, the reasoning panel, and before/after results (measured by running `evaluate.py`) | _to fill in_ | _to fill in_ |
| 2026-12-22 | We tested the site and found that "the oven made the room so hott!!!" turned the oven on | Found the cause and added two rules (event, comfort) with tests | Tried the sentence on the site | We found this error in the AI's first rules and had it corrected |
| 2026-12-22 | "It's not cold in here" raised the heating. We decided that it should lower it | Wrote our decision as a rule, with tests, and added the "not too cold" case | _to fill in_ | The meaning of the rule was our decision |
| 2026-12-24 | Compare the repo with the guidelines and write down the state of the project | Ran the tests and `evaluate.py` again, tried new sentences, listed the bugs found, wrote `PROGRESS.md` | _to fill in_ | _to fill in_ |
| 2026-12-24 | A design for reference resolution and syntactic ambiguity, before any code. We asked for code simple enough for all of us to explain | Three approaches with a recommendation (a small NLTK grammar), a trial of the grammar, `docs/step4-design.md`, and `data/dialogues.csv` with empty rows for our own dialogues | _to fill in_ | _to fill in_ |
| 2026-12-24 | Build step 4, the dashboard, voice input and a page for the live demo, while we revised for exams. We asked for hidden tests written by a separate agent | Grammar, memory, waiting list, feedback, Whisper, noise test, the new page, and all their tests and explanations. Three other AI agents wrote the 40 dialogues, answered them a second time, and labelled the dialogue acts | _to fill in_ | _to fill in_ |
| 2026-12-24 | Continue on its own while we revised, and avoid low-quality AI work | A separate AI agent tried to break the assistant, twice. It found wrong actions, a crash when drawing trees, and a mistake in the noise test. These were fixed, and all tests were run again | _to fill in_ | _to fill in_ |

## Still needed

- One example of an AI suggestion that we modified, corrected or rejected.
- How we verified the AI-generated code and linguistic explanations.

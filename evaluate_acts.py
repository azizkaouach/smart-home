"""Measures the dialogue-act tagger on the sentences of data/test.csv.

    .venv\\Scripts\\python evaluate_acts.py

The right acts are in data/test_acts.csv. Do not use the results to improve the rules.
"""
from pathlib import Path

from sklearn.metrics import accuracy_score, f1_score

from assistant import ACT_OF_INTENT, understand
from classifier import load
from context import Memory
from house import House

ACTS = ("request", "hint", "question", "prohibition", "problem", "feedback", "other")


def main():
    texts = {row["id"]: row["text"] for row in load("test.csv")}
    right, simple, tagger = [], [], []
    for row in load("test_acts.csv"):
        result = understand(texts[row["id"]], House(), Memory())
        right.append(row["act"])
        tagger.append(result["act"])
        # Without rules, every wish for an action looks like a request.
        simple.append(ACT_OF_INTENT.get(result["guess"], "request"))

    systems = {"always request": ["request"] * len(right), "classifier": simple, "+ rules": tagger}
    lines = [f"{'DIALOGUE ACTS':<18}{'n':>4}" + "".join(f"{name:>16}" for name in systems)]
    lines.append(f"{'correct':<18}{len(right):>4}" + "".join(f"{accuracy_score(right, s):>16.0%}" for s in systems.values()))
    lines.append(f"{'macro-F1':<22}" + "".join(
        f"{f1_score(right, s, labels=ACTS, average='macro', zero_division=0):>16.2f}" for s in systems.values()))
    lines += ["", "Found, number of sentences"]
    for act in ACTS:
        places = [i for i, one in enumerate(right) if one == act]
        lines.append(f"{act:<18}{len(places):>4}" + "".join(f"{sum(s[i] == act for i in places):>16}" for s in systems.values()))
    lines += ["", "What the rules said (columns) for each right act (rows)", f"{'':<14}" + "".join(f"{act:>13}" for act in ACTS)]
    for act in ACTS:
        lines.append(f"{act:<14}" + "".join(
            f"{sum(r == act and t == said for r, t in zip(right, tagger)):>13}" for said in ACTS))
    summary = "\n".join(lines) + "\n"
    print(summary)
    (Path(__file__).parent / "results" / "acts_summary.txt").write_text(summary, encoding="utf-8")


if __name__ == "__main__":
    main()

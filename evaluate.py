"""The final test: compares the systems on test.csv and saves every answer.

    .venv\\Scripts\\python evaluate.py

Do not use the results to improve the classifier or to write rules.
"""
import csv
from pathlib import Path

from sklearn.metrics import accuracy_score, f1_score

import keyword_baseline
from assistant import ACTIONS, interpret
from classifier import load

RESULTS = Path(__file__).parent / "results"


def main():
    rows = load("test.csv")
    for row in rows:
        row["keyword_intent"] = keyword_baseline.intent(row["text"])
        result = interpret(row["text"])
        row["model_intent"], row["model_sentiment"] = result["guess"], result["guessed_sentiment"]
        row["model_confidence"] = f"{result['confidence']:.2f}"
        row["model_acts"] = interpret(row["text"], linguistics=False)["sure"]
        row["rules_intent"], row["rules_sentiment"] = result["intent"], result["sentiment"]
        row["rules_act"], row["rules_acts"] = result["act"] or "", result["sure"]
        row["rules_reasons"] = "; ".join(result["reasons"])
        row["always_neutral"] = "neutral"

    lines = []

    def table(title, right, systems, groups):
        lines.extend(["", title, f"{'':<26}{'n':>5}" + "".join(f"{name:>16}" for name in systems)])
        for group, members in groups:
            scores = [accuracy_score([r[right] for r in members], [r[column] for r in members])
                      for column in systems.values()]
            lines.append(f"{group:<26}{len(members):>5}" + "".join(f"{score:>16.0%}" for score in scores))

    def macro_f1(right, systems):
        scores = [f1_score([r[right] for r in rows], [r[column] for r in rows], average="macro", zero_division=0)
                  for column in systems.values()]
        lines.append(f"{'macro-F1, all sentences':<31}" + "".join(f"{score:>16.2f}" for score in scores))

    def by(column):
        values = sorted({row[column] for row in rows})
        return [(value or "(none)", [r for r in rows if r[column] == value]) for value in values]

    intent_systems = {"keywords": "keyword_intent", "classifier": "model_intent", "+ rules": "rules_intent"}
    table("INTENT, % correct", "intent", intent_systems, [("all", rows), *by("source")])
    macro_f1("intent", intent_systems)
    table("INTENT, % correct by challenge", "intent", intent_systems, by("challenge"))

    sentiment_systems = {"always neutral": "always_neutral", "classifier": "model_sentiment", "+ rules": "rules_sentiment"}
    table("SENTIMENT, % correct", "sentiment", sentiment_systems, [("all", rows), *by("source"), *by("sentiment")])
    macro_f1("sentiment", sentiment_systems)

    lines += ["", "WHAT THE RULES CHANGED"]
    for right, before, after in (("intent", "model_intent", "rules_intent"),
                                 ("sentiment", "model_sentiment", "rules_sentiment")):
        fixed = sum(r[before] != r[right] == r[after] for r in rows)
        broken = sum(r[before] == r[right] != r[after] for r in rows)
        lines.append(f"{right:<12}fixed {fixed:>3}   broke {broken:>3}")

    # A wrong action is worse than asking again, so we count it separately.
    lines += ["", f"WHAT THE HOUSE WOULD DO, out of {len(rows)}", f"{'':<14}{'wrong actions':>15}{'asks instead':>15}"]
    for name, column, acts in (("keywords", "keyword_intent", None), ("classifier", "model_intent", "model_acts"),
                               ("+ rules", "rules_intent", "rules_acts")):
        answered = [r for r in rows if acts is None or r[acts]]
        wrong = sum(r[column] in ACTIONS and r[column] != r["intent"] for r in answered)
        lines.append(f"{name:<14}{wrong:>15}{len(rows) - len(answered):>15}")

    RESULTS.mkdir(exist_ok=True)
    summary = "\n".join(lines).strip() + "\n"
    print(summary)
    (RESULTS / "classifier_summary.txt").write_text(summary, encoding="utf-8")
    columns = [column for column in rows[0] if column not in ("checked_by", "always_neutral")]
    with (RESULTS / "classifier_answers.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()

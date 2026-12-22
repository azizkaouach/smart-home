"""Compares classifier versions using ONLY the training data.

Cross-validation: split the training data in 5, train on 4 parts, test on the
fifth, and repeat. test.csv is not used, so it stays a fair final test.

    .venv\\Scripts\\python compare_models.py
"""
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_val_score

from classifier import CHOSEN_ALPHA, CHOSEN_FEATURES, FEATURES, build, load

if __name__ == "__main__":
    rows = load("training.csv")
    texts = [row["text"] for row in rows]
    folds = StratifiedKFold(5, shuffle=True, random_state=42)
    print("Average macro-F1 over 5 folds (1.00 = perfect)\n")
    print(f"{'features':<26}{'alpha':>7}{'intent':>9}{'sentiment':>11}")
    for features in FEATURES:
        for alpha in (1, 0.1, 0.01, 0.001):
            scores = [cross_val_score(build(features, alpha), texts, [row[target] for row in rows],
                                      cv=folds, scoring="f1_macro", n_jobs=4).mean()
                      for target in ("intent", "sentiment")]
            print(f"{features:<26}{alpha:>7}{scores[0]:>9.3f}{scores[1]:>11.3f}")

    # How sure must the intent classifier be before the house acts?
    model = build(CHOSEN_FEATURES, CHOSEN_ALPHA)
    intents = [row["intent"] for row in rows]
    sureness = cross_val_predict(model, texts, intents, cv=folds, method="predict_proba", n_jobs=4)
    labels = sorted(set(intents))
    guesses = [(max(row), labels[row.argmax()] == intent) for row, intent in zip(sureness, intents)]
    print("\nMinimum confidence -> sentences answered, and how many of those are right")
    for limit in (0, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6):
        kept = [right for confidence, right in guesses if confidence >= limit]
        print(f"{limit:>6.2f}{len(kept) / len(guesses):>12.0%}{sum(kept) / len(kept):>10.0%}")

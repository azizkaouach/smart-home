"""Shows what the rules change on the TRAINING sentences. Use this to improve rules.

Each sentence is classified by a model that did not see it (5-fold
cross-validation), and then by the same model plus the rules.

    .venv\\Scripts\\python develop_rules.py
"""
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from classifier import CHOSEN_ALPHA, CHOSEN_FEATURES, build, load
from rules import analyse

if __name__ == "__main__":
    rows = load("training.csv")
    texts = [row["text"] for row in rows]
    analyses = [analyse(text) for text in texts]
    folds = StratifiedKFold(5, shuffle=True, random_state=42)
    for target in ("intent", "sentiment"):
        right = [row[target] for row in rows]
        off = cross_val_predict(build(CHOSEN_FEATURES, CHOSEN_ALPHA), texts, right, cv=folds, n_jobs=4)
        on = [analysis[target] or guess for analysis, guess in zip(analyses, off)]
        fixed = sum(a != r == b for r, a, b in zip(right, off, on))
        broken = [(t, r, b) for t, r, a, b in zip(texts, right, off, on) if a == r != b]
        print(f"\n{target.upper()}  correct: {accuracy_score(right, off):.0%} -> {accuracy_score(right, on):.0%}"
              f"   macro-F1: {f1_score(right, off, average='macro'):.2f} -> {f1_score(right, on, average='macro'):.2f}")
        print(f"The rules fixed {fixed} sentences and broke {len(broken)}:")
        for text, label, answer in broken:
            print(f"  {text}  [{label}, rules say {answer}]")
        wrong = [(t, r, a[target]) for t, r, a in zip(texts, right, analyses) if a[target] and a[target] != r]
        print("All wrong rule decisions:", len(wrong))
        for text, label, answer in wrong:
            print(f"  {text}  [{label}, rules say {answer}]")

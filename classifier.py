"""The intent and sentiment classifiers: text -> numbers -> label.

1. normalize() makes all sentences look alike (small letters, no punctuation).
2. TF-IDF turns a sentence into numbers. A word counts more if it is frequent in
   the sentence and rare in the other sentences.
3. Logistic Regression learns how much each number points to each label.
"""
import csv
import re
from pathlib import Path

from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union

DATA = Path(__file__).parent / "data"


def load(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def normalize(text):
    """"Don't open it!" -> "dont open it".

    Needed because MASSIVE has no capitals or punctuation and our own sentences
    do. Otherwise the model could recognise the source instead of the meaning.
    """
    text = re.sub(r"['’]", "", text.lower())
    return " ".join(re.findall(r"[a-z0-9]+", text))


def words(vectorizer=TfidfVectorizer):
    # Single words and pairs of words ("turn off"). We keep "stop words" such as
    # on, off, not: removing them would delete the meaning of a command.
    return vectorizer(preprocessor=normalize, token_pattern=r"\S+", ngram_range=(1, 2))


def letters():
    # Pieces of 2 to 4 letters, so "windwo" still looks like "window".
    return TfidfVectorizer(preprocessor=normalize, analyzer="char_wb", ngram_range=(2, 4))


FEATURES = {
    "bag of words": lambda: words(CountVectorizer),
    "TF-IDF words": words,
    "TF-IDF words + letters": lambda: make_union(words(), letters()),
}


def build(features, alpha):
    # alpha: higher = simpler model, less able to memorise the training sentences.
    # "balanced": rare labels count as much as frequent ones.
    return make_pipeline(FEATURES[features](),
                         LogisticRegression(alpha=alpha, class_weight="balanced", max_iter=2000))


# Chosen with compare_models.py, using the training data only.
CHOSEN_FEATURES = "TF-IDF words + letters"
CHOSEN_ALPHA = 0.01

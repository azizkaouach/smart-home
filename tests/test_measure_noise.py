import csv

from measure_noise import FOLDER, background


def test_the_background_never_says_the_tested_words():
    with (FOLDER / "data" / "minimal_pairs.csv").open(encoding="utf-8", newline="") as file:
        pairs = list(csv.DictReader(file))
    for pair in pairs:
        allowed = background(pairs, pair)
        assert len(allowed) >= 8
        assert not allowed & {pair["id"] + "a", pair["id"] + "b", "P1a", "P1b", "P2a", "P2b", "P6a"}

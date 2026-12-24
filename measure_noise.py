"""The minimal-pair test: does the house hear "on" or "off" when it is noisy?

    .venv\\Scripts\\python measure_noise.py recordings

The folder holds one folder per speaker, with a recording of each sentence of
data/minimal_pairs.csv: P1a, P1b, P2a... The page /record makes them.
Each recording is tested clean, with white noise, and with other people talking. The
people in the background never say the tested word, its partner, "on" or "off":
otherwise Whisper could hear the right word, or the opposite, from the noise.
"""
import csv
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

FOLDER = Path(__file__).parent
CONDITIONS = [("clean", None), ("white noise", 10), ("white noise", 0), ("people talking", 10), ("people talking", 0)]


def add_noise(speech, noise, ratio):
    """ratio: the signal-to-noise ratio in decibels. 0 = the noise is as strong as the voice."""
    voice = speech[np.abs(speech) > 0.02 * np.abs(speech).max()]  # the pauses do not count
    strength = np.sqrt(np.mean(voice ** 2) / np.mean(noise ** 2)) / 10 ** (ratio / 20)
    mixed = speech + noise * strength
    return (mixed / max(1, np.abs(mixed).max())).astype(np.float32)


def background(pairs, tested):
    """The ids of the sentences that may be spoken in the background while `tested` is tested."""
    avoid = {tested["word_a"], tested["word_b"], "on", "off"}
    return {pair["id"] + side for pair in pairs for side in "ab"
            if not avoid & set(re.findall(r"[a-z]+", pair[f"sentence_{side}"].lower()))}


def hear_speaker(folder, all_folders):
    """Every sentence of one speaker, in every condition."""
    from faster_whisper.audio import decode_audio
    from speech import transcribe
    random = np.random.default_rng(42)  # the same noise each time
    talkers = [other for other in all_folders if other != folder] or [folder]
    voices = [(file.stem, decode_audio(str(file))) for other in talkers for file in sorted(Path(other).iterdir())]
    results = []
    with (FOLDER / "data" / "minimal_pairs.csv").open(encoding="utf-8", newline="") as file:
        pairs = list(csv.DictReader(file))
    for pair in pairs:
        others = [voice for number, voice in voices if number in background(pairs, pair)]
        for side, other in ("ab", "ba"):
            files = list(Path(folder).glob(f"{pair['id']}{side}.*"))
            if not files:
                continue
            speech = decode_audio(str(files[0]))
            for noise_name, ratio in CONDITIONS:
                sound = speech
                if noise_name == "white noise":
                    sound = add_noise(speech, random.normal(size=len(speech)), ratio)
                elif noise_name == "people talking":
                    talk = sum(np.roll(np.resize(one, len(speech)), random.integers(len(speech)))
                               for one in (others[i] for i in random.choice(len(others), 4)))
                    sound = add_noise(speech, talk, ratio)
                answer = transcribe(sound)
                said, partner = pair[f"word_{side}"], pair[f"word_{other}"]

                def outcome(text):
                    words = re.findall(r"[a-z]+", text.lower())
                    return "right" if said in words else "partner" if partner in words else "other"
                results.append({
                    "speaker": Path(folder).name, "condition": noise_name + ("" if ratio is None else f" {ratio} dB"),
                    "id": pair["id"] + side, "said": said, "heard": answer["heard"], "after repair": answer["text"],
                    "asked": answer["check"] is not None, "whisper": outcome(answer["heard"]), "repaired": outcome(answer["text"])})
    return results


def main(folder):
    folders = sorted(str(one) for one in Path(folder).iterdir() if one.is_dir())
    with ProcessPoolExecutor(min(3, len(folders))) as pool:
        rows = [row for part in pool.map(hear_speaker, folders, [folders] * len(folders)) for row in part]
    name = Path(folder).name
    with (FOLDER / "results" / f"noise_{name}.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    summary = summarise(rows)
    print(summary)
    (FOLDER / "results" / f"noise_{name}.txt").write_text(summary, encoding="utf-8")


def summarise(rows):
    conditions = list(dict.fromkeys(row["condition"] for row in rows))
    lines = [f"Speakers: {', '.join(dict.fromkeys(row['speaker'] for row in rows))}", ""]

    onoff = [row for row in rows if row["said"] in ("on", "off")]
    lines += ["ON / OFF: both make sense, so the house must ask when it is unsure",
              f"{'':<24}{'n':>5}{'right':>8}{'opposite':>10}{'other':>8}{'opposite, asked':>18}{'right, asked':>15}"]
    for condition in conditions:
        group = [row for row in onoff if row["condition"] == condition]
        count = Counter(row["whisper"] for row in group)
        caught, needless = (sum(row["whisper"] == what and row["asked"] in (True, "True") for row in group)
                            for what in ("partner", "right"))
        lines.append(f"{condition:<24}{len(group):>5}{count['right']:>8}{count['partner']:>10}{count['other']:>8}{caught:>18}{needless:>15}")

    # Only the first word of these pairs makes sense in a house: heat, but not seat.
    home = [row for row in rows if row["said"] not in ("on", "off") and row["id"].endswith("a")]
    lines += ["", "WORDS OF THE HOUSE (heat, not seat): right before and after the repair",
              f"{'':<24}{'n':>5}{'Whisper':>10}{'+ repair':>10}"]
    for condition in conditions:
        group = [row for row in home if row["condition"] == condition]
        lines.append(f"{condition:<24}{len(group):>5}" + "".join(
            f"{sum(row[system] == 'right' for row in group):>10}" for system in ("whisper", "repaired")))

    lines += ["", "ERRORS OF WHISPER FOR EACH PAIR, all conditions", f"{'':<24}{'n':>5}{'wrong':>8}{'took the partner':>18}"]
    for number in dict.fromkeys(row["id"][:-1] for row in rows):
        group = [row for row in rows if row["id"][:-1] == number]
        words = " / ".join(dict.fromkeys(row["said"] for row in group))
        lines.append(f"{number + ' ' + words:<24}{len(group):>5}{sum(row['whisper'] != 'right' for row in group):>8}"
                     f"{sum(row['whisper'] == 'partner' for row in group):>18}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else FOLDER / "recordings")

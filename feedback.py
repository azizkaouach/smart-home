"""Stores what users feel about the house, for the feedback dashboard.

Every message with a positive or negative sentiment is one line of a file, so it
is still there after a restart.
"""
import json
from datetime import datetime
from pathlib import Path


class Feedback:
    def __init__(self, path):
        self.path = Path(path)

    def add(self, text, sentiment, device, spoken):
        if sentiment == "neutral":
            return
        entry = {"time": datetime.now().isoformat(timespec="seconds"), "text": text,
                 "sentiment": sentiment, "device": device, "spoken": spoken}
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def grouped(self):
        """{"negative": [...], "positive": [...]}, newest first."""
        lines = self.path.read_text(encoding="utf-8").splitlines() if self.path.exists() else []
        entries = [json.loads(line) for line in reversed(lines)]
        return {sentiment: [entry for entry in entries if entry["sentiment"] == sentiment]
                for sentiment in ("negative", "positive")}

    def clear(self):
        self.path.unlink(missing_ok=True)

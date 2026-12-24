"""The web server. It connects the page, the assistant and the house."""
import csv
import io
import re
from pathlib import Path
from threading import Thread

from flask import Flask, jsonify, render_template, request

from assistant import phrase, remembered, reply_for, understand
from context import Memory
from feedback import Feedback
from house import House
from speech import model as load_speech_model, transcribe

FOLDER = Path(__file__).parent
FEEDBACK_FILE = FOLDER / "feedback.jsonl"
RECORDINGS = FOLDER / "recordings"


def create_app():
    app = Flask(__name__)
    house, memory = House(), Memory()  # kept in memory: restarting resets them
    feedback = Feedback(FEEDBACK_FILE)

    def json_body():
        body = request.get_json(silent=True)
        return body if isinstance(body, dict) else {}

    def situation():
        waiting = [{"minutes": later["minutes"], "text": phrase([{**later, "minutes": 0}])} for later in house.waiting]
        return {**house.state(), "waiting": waiting}

    @app.get("/")
    def page():
        return render_template("index.html")

    @app.get("/api/state")
    def get_state():
        return jsonify(situation())

    @app.post("/api/command")
    def command():
        """A sentence, typed or spoken."""
        body = json_body()
        text = body.get("text")
        if not isinstance(text, str) or not text.strip():
            return jsonify(error="Type something first."), 400
        result = understand(text, house, memory, linguistics=body.get("linguistics") is not False)
        for unwanted in result["cancelled"]:
            house.cancel(**unwanted)
        for action in result["actions"]:
            house.apply(**action)
        try:
            feedback.add(text, result["sentiment"], result["mentioned"], body.get("spoken") is True)
        except OSError as error:  # the house has already acted, so the page needs its answer
            app.logger.error("Feedback was not saved: %s", error)
        return jsonify(reply=reply_for(result, house.state()), reasoning=result, state=situation(),
                       memory=remembered(memory))

    @app.post("/api/speech")
    def speech():
        """Sound from the microphone. Only returns the words: the page then sends them
        to /api/command, exactly like a typed sentence."""
        sound = request.get_data()
        if not sound:
            return jsonify(error="No sound arrived."), 400
        try:
            return jsonify(transcribe(io.BytesIO(sound)))
        except Exception as error:  # no model, broken sound: the page must stay usable
            app.logger.error("Speech: %s", error)
            return jsonify(error="I can't use the microphone right now. You can still type."), 503

    @app.post("/api/action")
    def action():
        """A direct click on the house or a button. No language involved."""
        body = json_body()
        try:
            house.apply(body.get("device"), body.get("action"), body.get("room"))
        except (ValueError, TypeError) as error:
            return jsonify(error=str(error)), 400
        return jsonify(state=situation())

    @app.post("/api/wait")
    def wait():
        """The "+10 minutes" button."""
        house.wait(10)
        return jsonify(state=situation())

    @app.post("/api/reset")
    def reset():
        """A fresh house and an empty memory. The feedback stays."""
        house.__init__()
        memory.__init__()
        return jsonify(state=situation())

    # ---------- recording our own voices for the noise test ----------
    def pairs():
        with (FOLDER / "data" / "minimal_pairs.csv").open(encoding="utf-8", newline="") as file:
            return [(row["id"] + side, row[f"sentence_{side}"]) for row in csv.DictReader(file) for side in "ab"]

    @app.get("/record")
    def record_page():
        return render_template("record.html", sentences=pairs())

    @app.post("/api/recording")
    def save_recording():
        speaker, number, sound = request.args.get("speaker", ""), request.args.get("id"), request.get_data()
        if not re.fullmatch(r"[A-Za-z]{1,12}", speaker) or number not in dict(pairs()) or not sound:
            return jsonify(error="Give your initials (letters only) and record a sentence."), 400
        (RECORDINGS / speaker).mkdir(parents=True, exist_ok=True)
        (RECORDINGS / speaker / f"{number}.webm").write_bytes(sound)
        return jsonify(saved=number)

    @app.get("/api/feedback")
    def get_feedback():
        return jsonify(feedback.grouped())

    @app.delete("/api/feedback")
    def clear_feedback():
        feedback.clear()
        return jsonify(feedback.grouped())

    return app


if __name__ == "__main__":
    Thread(target=load_speech_model, daemon=True).start()  # so the first spoken sentence is not slow
    create_app().run(host="127.0.0.1", port=5000)

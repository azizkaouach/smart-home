"""The web server. It connects the page, the assistant and the house."""
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from assistant import phrase, reply_for, understand
from context import Memory
from feedback import Feedback
from house import House

FEEDBACK_FILE = Path(__file__).parent / "feedback.jsonl"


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
        for action in result["actions"]:
            house.apply(**action)
        feedback.add(text, result["sentiment"], result["mentioned"], body.get("spoken") is True)
        return jsonify(reply=reply_for(result, house.state()), reasoning=result, state=situation())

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

    @app.get("/api/feedback")
    def get_feedback():
        return jsonify(feedback.grouped())

    @app.delete("/api/feedback")
    def clear_feedback():
        feedback.clear()
        return jsonify(feedback.grouped())

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)

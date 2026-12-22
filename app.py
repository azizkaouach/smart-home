"""The web server. It connects the page, the assistant and the house."""
from flask import Flask, jsonify, render_template, request

from assistant import interpret, reply_for
from house import House


def create_app():
    app = Flask(__name__)
    house = House()  # one house, kept in memory: restarting resets it

    def json_body():
        body = request.get_json(silent=True)
        return body if isinstance(body, dict) else {}

    @app.get("/")
    def page():
        return render_template("index.html")

    @app.get("/api/state")
    def get_state():
        return jsonify(house.state())

    @app.post("/api/command")
    def command():
        """A sentence from the chat box."""
        body = json_body()
        text = body.get("text")
        if not isinstance(text, str) or not text.strip():
            return jsonify(error="Type something first."), 400
        result = interpret(text, linguistics=body.get("linguistics") is not False)
        if result["device"]:
            house.apply(result["device"], result["action"], result["room"])
        state = house.state()
        return jsonify(reply=reply_for(result, state), reasoning=result, state=state)

    @app.post("/api/action")
    def action():
        """A direct click on the house or a button. No language involved."""
        body = json_body()
        try:
            house.apply(body.get("device"), body.get("action"), body.get("room"))
        except (ValueError, TypeError) as error:
            return jsonify(error=str(error)), 400
        return jsonify(state=house.state())

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)

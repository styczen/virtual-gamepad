from flask import Flask, send_from_directory
from flask_socketio import SocketIO
from pathlib import Path

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")
BASE_DIR = Path(__file__).parent


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/static/<path:path>")
def static_files(path):
    return send_from_directory(BASE_DIR / "static", path)


@socketio.on("joystick_move")
def handle_joystick(data):
    stick = data.get("stick")
    x = data.get("x")
    y = data.get("y")
    print(f"[{stick}] x={x:.2f}, y={y:.2f}")


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000)


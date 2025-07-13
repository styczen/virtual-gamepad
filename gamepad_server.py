import argparse
from pathlib import Path
import typing as t

import rclpy
from rclpy.node import Node
from rclpy.publisher import Publisher
from geometry_msgs.msg import Twist

from flask import Flask, send_from_directory
from flask_socketio import SocketIO

node: t.Optional[Node] = None
twist_pub: t.Optional[Publisher] = None
app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")
left = {"x": 0.0, "y": 0.0}
right = {"x": 0.0, "y": 0.0}
BASE_DIR = Path(__file__).parent


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/static/<path:path>")
def static_files(path):
    return send_from_directory(BASE_DIR / "static", path)


@socketio.on("joystick_move")
def handle_joystick(data: dict) -> None:
    stick = data.get("stick")
    x = data.get("x")
    y = data.get("y")
    node.get_logger().info(f"[{stick}] x={x:.2f}, y={y:.2f}")
    twist_msg = Twist()
    if stick == "left":
        left["x"] = x
        left["y"] = y
    elif stick == "right":
        right["x"] = x
        right["y"] = y
    twist_msg.linear.x = float(left["y"])
    twist_msg.linear.y = -float(left["x"])
    twist_msg.linear.z = float(right["y"])
    twist_msg.angular.z = -float(right["x"])
    twist_pub.publish(twist_msg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Virtual Gamepad Server",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--host",
        type=str,
        required=False,
        default="0.0.0.0",
        help="Host address to bind the server",
    )
    parser.add_argument(
        "--port",
        type=int,
        required=False,
        default=9000,
        help="Port to run the server on",
    )
    args, _ = parser.parse_known_args()
    host: str = args.host
    port: int = args.port

    rclpy.init()
    node = rclpy.create_node("virtual_gamepad")
    twist_pub = node.create_publisher(Twist, "cmd_vel", 10)
    node.get_logger().info(f"Starting server on {host}:{port}")
    socketio.run(app, host, port)
    if rclpy.ok():
        rclpy.shutdown()

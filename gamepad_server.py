#!/usr/bin/env python3
"""
virtual_gamepad_server.py

Standard Xbox controller via uinput exposed over Flask-SocketIO.

Handled:
- Sticks:  ABS_X/ABS_Y (left), ABS_RX/ABS_RY (right)  -> -32768..32767
- Triggers: ABS_Z (LT), ABS_RZ (RT)                   -> 0..1023
- D-pad:   ABS_HAT0X/ABS_HAT0Y                        -> -1,0,1
- Buttons: A, B, X, Y, LB, RB, Back(View), Start(Menu), Guide, L3, R3
"""

from __future__ import annotations

import argparse
import logging
import signal
from dataclasses import dataclass, asdict, field
from pathlib import Path
import typing as t

from flask import Flask, send_from_directory, jsonify
from flask_socketio import SocketIO
import uinput

# ---------- Config ----------
BASE_DIR = Path(__file__).parent

# Axis ranges
STICK_MIN, STICK_MAX = -32768, 32767
TRIG_MIN, TRIG_MAX = 0, 1023
HAT_MIN, HAT_MAX = -1, 1

# uinput identity similar to Xbox One pad
VENDOR_ID = 0x045E
PRODUCT_ID = 0x02EA
DEVICE_NAME = "Xbox One Controller"

logging.basicConfig(
    level=logging.INFO, format="[%(asctime)s] %(levelname)s: %(message)s"
)
log = logging.getLogger("virtual_gamepad")


# ---------- Helpers ----------
def clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, v))


def float11_to_range(v: float, lo: int, hi: int) -> int:
    v = max(-1.0, min(1.0, float(v)))
    if lo < 0 < hi:
        mid = (lo + hi) / 2.0
        half = (hi - lo) / 2.0
        return int(round(mid + v * half))
    span = hi - lo
    return int(round(lo + (v + 1.0) * 0.5 * span))


def float01_to_range(v: float, lo: int, hi: int) -> int:
    v = max(0.0, min(1.0, float(v)))
    return int(round(lo + v * (hi - lo)))


# ---------- State ----------
@dataclass
class Stick:
    x: float = 0.0  # -1..1
    y: float = 0.0  # -1..1


@dataclass
class Triggers:
    left: float = 0.0  # 0..1
    right: float = 0.0  # 0..1


@dataclass
class DPad:
    x: int = 0  # -1,0,1
    y: int = 0  # -1,0,1


@dataclass
class PadState:
    left: Stick = Stick()
    right: Stick = Stick()
    triggers: Triggers = Triggers()
    dpad: DPad = DPad()
    buttons: dict[str, bool] = field(default_factory=dict)


# ---------- Virtual pad ----------
class VirtualXboxGamepad:
    def __init__(self, name: str, vendor: int, product: int):
        events = (
            # Sticks
            uinput.ABS_X + (STICK_MIN, STICK_MAX, 0, 0),
            uinput.ABS_Y + (STICK_MIN, STICK_MAX, 0, 0),
            uinput.ABS_RX + (STICK_MIN, STICK_MAX, 0, 0),
            uinput.ABS_RY + (STICK_MIN, STICK_MAX, 0, 0),
            # Triggers
            uinput.ABS_Z + (TRIG_MIN, TRIG_MAX, 0, 0),
            uinput.ABS_RZ + (TRIG_MIN, TRIG_MAX, 0, 0),
            # D-pad (HAT)
            uinput.ABS_HAT0X + (HAT_MIN, HAT_MAX, 0, 0),
            uinput.ABS_HAT0Y + (HAT_MIN, HAT_MAX, 0, 0),
            # Buttons
            uinput.BTN_A,
            uinput.BTN_B,
            uinput.BTN_X,
            uinput.BTN_Y,
            uinput.BTN_TL,
            uinput.BTN_TR,  # LB, RB
            uinput.BTN_SELECT,  # Back / View
            uinput.BTN_START,  # Start / Menu
            uinput.BTN_MODE,  # Guide / Xbox
            uinput.BTN_THUMBL,
            uinput.BTN_THUMBR,  # L3, R3
        )
        self._dev = uinput.Device(events, name=name, vendor=vendor, product=product)
        log.info("uinput device ready: %s (0x%04X:0x%04X)", name, vendor, product)

        self.button_map: dict[str, int] = {
            # Face
            "A": uinput.BTN_A,
            "B": uinput.BTN_B,
            "X": uinput.BTN_X,
            "Y": uinput.BTN_Y,
            # Shoulders
            "LB": uinput.BTN_TL,
            "RB": uinput.BTN_TR,
            "LEFT_BUMPER": uinput.BTN_TL,
            "RIGHT_BUMPER": uinput.BTN_TR,  # aliases
            # Center
            "BACK": uinput.BTN_SELECT,
            "VIEW": uinput.BTN_SELECT,
            "START": uinput.BTN_START,
            "MENU": uinput.BTN_START,
            "GUIDE": uinput.BTN_MODE,
            "HOME": uinput.BTN_MODE,
            "XBOX": uinput.BTN_MODE,
            # Stick clicks
            "L3": uinput.BTN_THUMBL,
            "R3": uinput.BTN_THUMBR,
            "LEFT_STICK_CLICK": uinput.BTN_THUMBL,
            "RIGHT_STICK_CLICK": uinput.BTN_THUMBR,
        }

    def emit_state(self, s: PadState) -> None:
        lx = clamp(
            float11_to_range(s.left.x, STICK_MIN, STICK_MAX), STICK_MIN, STICK_MAX
        )
        ly = clamp(
            float11_to_range(s.left.y, STICK_MIN, STICK_MAX), STICK_MIN, STICK_MAX
        )
        rx = clamp(
            float11_to_range(s.right.x, STICK_MIN, STICK_MAX), STICK_MIN, STICK_MAX
        )
        ry = clamp(
            float11_to_range(s.right.y, STICK_MIN, STICK_MAX), STICK_MIN, STICK_MAX
        )
        lt = clamp(
            float01_to_range(s.triggers.left, TRIG_MIN, TRIG_MAX), TRIG_MIN, TRIG_MAX
        )
        rt = clamp(
            float01_to_range(s.triggers.right, TRIG_MIN, TRIG_MAX), TRIG_MIN, TRIG_MAX
        )
        dx = clamp(int(s.dpad.x), HAT_MIN, HAT_MAX)
        dy = clamp(int(s.dpad.y), HAT_MIN, HAT_MAX)

        self._dev.emit(uinput.ABS_X, lx, syn=False)
        self._dev.emit(uinput.ABS_Y, ly, syn=False)
        self._dev.emit(uinput.ABS_RX, rx, syn=False)
        self._dev.emit(uinput.ABS_RY, ry, syn=False)
        self._dev.emit(uinput.ABS_Z, lt, syn=False)
        self._dev.emit(uinput.ABS_RZ, rt, syn=False)
        self._dev.emit(uinput.ABS_HAT0X, dx, syn=False)
        self._dev.emit(uinput.ABS_HAT0Y, dy, syn=False)
        self._dev.syn()

    def emit_button(self, name: str, pressed: bool) -> None:
        ev = self.button_map.get(name)
        if ev is None:
            log.warning("Unknown button: %s", name)
            return
        self._dev.emit(ev, 1 if pressed else 0, syn=True)

    def destroy(self) -> None:
        try:
            self._dev.destroy()
        except Exception as e:
            log.warning("Destroy device error: %s", e)


# ---------- App ----------
def create_app(static_dir: Path) -> tuple[Flask, SocketIO]:
    app = Flask(__name__)
    socketio = SocketIO(app, cors_allowed_origins="*")

    @app.route("/")
    def index():
        return send_from_directory(static_dir, "index.html")

    @app.route("/static/<path:path>")
    def static_files(path):
        return send_from_directory(static_dir / "static", path)

    @app.route("/healthz")
    def healthz():
        return jsonify({"ok": True})

    return app, socketio


# ---------- Main ----------
def main():
    parser = argparse.ArgumentParser(description="Standard Xbox virtual gamepad server")
    parser.add_argument("--host", type=str, default="0.0.0.0")
    parser.add_argument("--port", type=int, default=9000)
    parser.add_argument("--device-name", type=str, default=DEVICE_NAME)
    parser.add_argument("--vendor", type=lambda x: int(x, 0), default=VENDOR_ID)
    parser.add_argument("--product", type=lambda x: int(x, 0), default=PRODUCT_ID)
    args = parser.parse_args()

    app, socketio = create_app(BASE_DIR)
    gamepad: t.Optional[VirtualXboxGamepad] = None
    state = PadState()

    @socketio.on("joystick_move")
    def on_joystick_move(data: dict) -> None:
        nonlocal state, gamepad
        if gamepad is None:
            return
        stick = data.get("stick")
        x = float(data.get("x", 0.0))
        y = float(data.get("y", 0.0))
        if stick == "left":
            state.left.x, state.left.y = x, y
        elif stick == "right":
            state.right.x, state.right.y = x, y
        gamepad.emit_state(state)

    @socketio.on("trigger_move")
    def on_trigger_move(data: dict) -> None:
        nonlocal state, gamepad
        if gamepad is None:
            return
        which = data.get("trigger")  # "left" or "right"
        val = float(data.get("value", 0.0))
        if which == "left":
            state.triggers.left = val
        elif which == "right":
            state.triggers.right = val
        gamepad.emit_state(state)

    @socketio.on("dpad_move")
    def on_dpad_move(data: dict) -> None:
        nonlocal state, gamepad
        if gamepad is None:
            return
        dx = clamp(int(data.get("x", 0)), HAT_MIN, HAT_MAX)
        dy = clamp(int(data.get("y", 0)), HAT_MIN, HAT_MAX)
        state.dpad.x, state.dpad.y = dx, dy
        gamepad.emit_state(state)

    @socketio.on("button_press")
    def on_button_press(data: dict) -> None:
        nonlocal state, gamepad
        if gamepad is None:
            return
        name = data.get("button")
        pressed = bool(data.get("pressed", False))
        if isinstance(name, str):
            state.buttons[name] = pressed
            gamepad.emit_button(name, pressed)

    def _shutdown(*_):
        try:
            socketio.stop()
        except Exception:
            pass

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    try:
        gamepad = VirtualXboxGamepad(args.device_name, args.vendor, args.product)
        log.info("Server on %s:%d", args.host, args.port)
        log.info("Initial state: %s", asdict(state))
        socketio.run(app, host=args.host, port=args.port)
    except Exception as e:
        log.error("Startup error: %s", e)
        log.error("Check permissions & uinput module (e.g., `sudo modprobe uinput`).")
    finally:
        if gamepad:
            gamepad.destroy()


if __name__ == "__main__":
    main()

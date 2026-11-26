#!/usr/bin/env python3
"""Local web controller for the Lab 8 ESP32 LEDs."""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from uuid import uuid4

LED_COLORS = ("red", "green", "yellow", "blue")
COMMAND_TOPIC = "ttpu/xudoyberganov/led"
STATE_TOPIC = "ttpu/xudoyberganov/led/state"
BUTTON_TOPIC = "ttpu/xudoyberganov/button"
DEVICE_TIMEOUT_SECONDS = 12
DEFAULT_BROKER = "turin.iotserver.uz"
DEFAULT_BROKER_PORT = 2890
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
WEB_FILE = PROJECT_ROOT / "web" / "index.html"


def load_env_file(path: Path) -> None:
    if not path.is_file():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            quote = value[0]
            value = value[1:-1]
            value = value.replace(f"\\{quote}", quote).replace("\\\\", "\\")
        os.environ.setdefault(key, value)


class LedController:
    def __init__(
        self,
        broker: str = DEFAULT_BROKER,
        port: int = DEFAULT_BROKER_PORT,
    ) -> None:
        self._lock = threading.Lock()
        self._mqtt_connected = False
        self._leds: dict[str, bool | None] = {color: None for color in LED_COLORS}
        self._last_seen: float | None = None
        self._last_seen_at: str | None = None
        self._button_pressed = False
        self.broker = broker
        self.broker_port = port
        self.client: Any = None

    def on_connect(
        self,
        client: Any,
        _userdata: Any,
        _flags: Any,
        reason_code: Any,
        _properties: Any,
    ) -> None:
        connected = reason_code == 0
        with self._lock:
            self._mqtt_connected = connected
        if connected:
            client.subscribe(STATE_TOPIC, qos=1)
            client.subscribe(BUTTON_TOPIC, qos=1)

    def on_disconnect(
        self,
        _client: Any,
        _userdata: Any,
        _disconnect_flags: Any,
        _reason_code: Any,
        _properties: Any,
    ) -> None:
        with self._lock:
            self._mqtt_connected = False

    def on_message(self, _client: Any, _userdata: Any, message: Any) -> None:
        value = message.payload.decode("utf-8", errors="replace").strip().lower()
        if message.topic == BUTTON_TOPIC:
            if value not in ("pressed", "released"):
                return
            pressed = value == "pressed"
            with self._lock:
                self._button_pressed = pressed
            return

        if message.topic != STATE_TOPIC:
            return
        for color in LED_COLORS:
            if value == f"{color}on":
                state = True
            elif value == f"{color}off":
                state = False
            else:
                continue

            with self._lock:
                self._leds[color] = state
                self._last_seen = time.monotonic()
                self._last_seen_at = datetime.now(timezone.utc).isoformat()
            return

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            last_seen = self._last_seen
            return {
                "mqtt_connected": self._mqtt_connected,
                "device_online": (
                    self._mqtt_connected
                    and last_seen is not None
                    and time.monotonic() - last_seen <= DEVICE_TIMEOUT_SECONDS
                ),
                "last_seen": self._last_seen_at,
                "broker": f"{self.broker}:{self.broker_port}",
                "leds": self._leds.copy(),
                "button": {"pressed": self._button_pressed},
            }

    def set_led(self, color: str, enabled: bool) -> None:
        status = self.snapshot()
        if not status["mqtt_connected"]:
            raise RuntimeError("MQTT broker bilan aloqa yo‘q.")
        if not status["device_online"]:
            raise RuntimeError("ESP32 hozir tarmoqda ko‘rinmayapti.")

        info = self.client.publish(
            COMMAND_TOPIC,
            f"{color}{'on' if enabled else 'off'}",
            qos=1,
        )
        if info.rc != 0:
            raise RuntimeError("Buyruq MQTT brokerga yuborilmadi.")
        info.wait_for_publish(timeout=2)
        if not info.is_published():
            raise TimeoutError("MQTT brokerdan tasdiq kelmadi.")


def make_handler(controller: LedController) -> type[BaseHTTPRequestHandler]:
    class RequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, data: dict[str, Any]) -> None:
            body = json.dumps(data).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/api/state":
                self._send_json(200, controller.snapshot())
                return
            if self.path not in ("/", "/index.html"):
                self.send_error(404)
                return

            content = WEB_FILE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)

        def do_POST(self) -> None:
            if self.path != "/api/led":
                self.send_error(404)
                return

            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 1 or length > 1024:
                    raise ValueError("So‘rov hajmi noto‘g‘ri.")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError("So‘rov JSON obyekt bo‘lishi kerak.")
                color = payload.get("color")
                enabled = payload.get("on")
                if color not in LED_COLORS or type(enabled) is not bool:
                    raise ValueError("LED rangi yoki holati noto‘g‘ri.")
                controller.set_led(color, enabled)
            except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
                self._send_json(400, {"error": str(error)})
                return
            except (RuntimeError, TimeoutError) as error:
                self._send_json(503, {"error": str(error)})
                return

            self._send_json(202, {"ok": True})

        def log_message(self, format: str, *args: Any) -> None:
            print(f"[web] {self.address_string()} - {format % args}")

    return RequestHandler


def main() -> None:
    load_env_file(ENV_FILE)
    parser = argparse.ArgumentParser(description="Lab 8 ESP32 LED web control")
    parser.add_argument("--host", default="127.0.0.1", help="Web server address")
    parser.add_argument("--port", type=int, default=8000, help="Web server port")
    args = parser.parse_args()

    username = os.environ.get("MQTT_USERNAME")
    password = os.environ.get("MQTT_PASSWORD")
    if not username or not password:
        parser.error("MQTT_USERNAME va MQTT_PASSWORD muhit o‘zgaruvchilarini kiriting.")

    try:
        from paho.mqtt import client as mqtt
    except ImportError as error:
        raise SystemExit(
            "Python kutubxonasi topilmadi. O‘rnating: python -m pip install -r requirements.txt"
        ) from error

    broker = os.environ.get("MQTT_BROKER", "turin.iotserver.uz")
    broker_port = int(os.environ.get("MQTT_PORT", "2890"))
    controller = LedController(broker, broker_port)
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"lab8-web-{uuid4().hex[:8]}",
    )
    client.username_pw_set(username, password)
    client.on_connect = controller.on_connect
    client.on_disconnect = controller.on_disconnect
    client.on_message = controller.on_message
    controller.client = client
    server = ThreadingHTTPServer((args.host, args.port), make_handler(controller))
    client.connect_async(broker, broker_port, keepalive=60)
    client.loop_start()

    display_host = "<kompyuter-IP>" if args.host == "0.0.0.0" else args.host
    print(f"Web boshqaruv sahifasi: http://{display_host}:{args.port}")
    print(f"MQTT broker: {broker}:{broker_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer to‘xtatildi.")
    finally:
        server.server_close()
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
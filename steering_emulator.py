#!/usr/bin/env python3
"""
Minimal steering / servo emulator for OpenC3 COSMOS over MQTT.

Deliberately dumb: no COSMOS imports, no dependencies beyond paho-mqtt.
If this works with mosquitto_pub/mosquitto_sub, it will work with COSMOS.

    pip install paho-mqtt
    ./steering_emulator.py --host 192.168.1.50

Subscribes: steering/cmd    Publishes: steering/tlm  (2 Hz JSON)
"""

import argparse
import json
import math
import sys
import threading
import time

try:
    import paho.mqtt.client as mqtt
except ImportError:
    sys.exit("paho-mqtt not installed.  pip install paho-mqtt")

MAX_RATE = 30.0    # degrees/sec slew limit
DEADBAND = 0.05    # degrees
RATE_HZ = 2.0      # telemetry rate - slow on purpose so logs are readable

state = {
    "counter": 0,
    "angle": 0.0,
    "target": 0.0,
    "rate": 0.0,
    "echo": 0,
    "state": 0,    # 0 = IDLE, 1 = SLEWING
}
lock = threading.Lock()


def on_connect(client, userdata, flags, rc, *args):
    if rc == 0:
        print("[emulator] connected to broker, subscribing to steering/cmd")
        client.subscribe("steering/cmd")
    else:
        print(f"[emulator] connect failed rc={rc}")


def on_message(client, userdata, msg):
    print(f"[emulator] RX {msg.topic}: {msg.payload!r}")
    try:
        cmd = json.loads(msg.payload)
    except (ValueError, TypeError):
        print("[emulator] payload was not valid JSON, ignoring")
        return

    with lock:
        name = cmd.get("cmd")
        if name == "set_angle":
            state["target"] = max(-45.0, min(45.0, float(cmd.get("angle", 0.0))))
            print(f"[emulator] new target angle: {state['target']:.2f}")
        elif name == "noop":
            state["echo"] = int(cmd.get("echo", 0))
            print(f"[emulator] noop, echo={state['echo']}")
        else:
            print(f"[emulator] unknown command: {name!r}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="localhost", help="MQTT broker host")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    args = parser.parse_args()

    # paho-mqtt 2.x requires an explicit callback API version; 1.x does not.
    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
    except AttributeError:
        client = mqtt.Client()

    client.on_connect = on_connect
    client.on_message = on_message

    print(f"[emulator] connecting to {args.host}:{args.port}")
    client.connect(args.host, args.port, keepalive=30)
    client.loop_start()

    dt = 1.0 / RATE_HZ
    try:
        while True:
            with lock:
                error = state["target"] - state["angle"]
                if abs(error) < DEADBAND:
                    state["angle"] = state["target"]
                    state["rate"] = 0.0
                    state["state"] = 0
                else:
                    step = math.copysign(min(abs(error), MAX_RATE * dt), error)
                    state["angle"] += step
                    state["rate"] = step / dt
                    state["state"] = 1

                state["counter"] = (state["counter"] + 1) % 0xFFFFFFFF
                payload = json.dumps({
                    "counter": state["counter"],
                    "angle": round(state["angle"], 3),
                    "target": round(state["target"], 3),
                    "rate": round(state["rate"], 3),
                    "echo": state["echo"],
                    "state": state["state"],
                })

            client.publish("steering/tlm", payload)
            print(f"[emulator] TX steering/tlm: {payload}")
            time.sleep(dt)
    except KeyboardInterrupt:
        print("\n[emulator] shutting down")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()

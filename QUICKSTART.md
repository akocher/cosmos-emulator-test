# Steering Emulator ↔ COSMOS: Connectivity Smoke Test

Goal: prove COSMOS can send a command to your emulator and receive telemetry
back. Nothing here is realistic yet — that's the next step.

```
  VM1 / host                VM2                     COSMOS host
  ┌──────────┐   1883   ┌──────────────┐   1883   ┌───────────────┐
  │ mosquitto│◄────────►│  emulator.py │◄────────►│ STEERING_INT  │
  └──────────┘          └──────────────┘          └───────────────┘
```

The broker can live anywhere all three can reach. Simplest: put it on the same
VM as the emulator.

---

## Step 1 — Start the broker

```bash
docker compose up -d          # from the emulator/ directory
docker logs -f mosquitto      # should show "opening ipv4 listen socket on port 1883"
```

No Docker? `apt install mosquitto mosquitto-clients` then
`mosquitto -c mosquitto.conf -v`.

Open port 1883 on the VM firewall:

```bash
sudo ufw allow 1883/tcp                     # Ubuntu
sudo firewall-cmd --add-port=1883/tcp --permanent && sudo firewall-cmd --reload  # RHEL
```

## Step 2 — Start the emulator

```bash
pip install paho-mqtt
python3 steering_emulator.py --host <BROKER_IP>
```

You should see a TX line twice a second.

## Step 3 — Verify the broker without COSMOS

This is the step that saves you hours. From a **third** terminal, ideally on the
COSMOS host itself:

```bash
mosquitto_sub -h <BROKER_IP> -t 'steering/#' -v      # watch telemetry
mosquitto_pub -h <BROKER_IP> -t steering/cmd -m '{"cmd":"noop","echo":42}'
mosquitto_pub -h <BROKER_IP> -t steering/cmd -m '{"cmd":"set_angle","angle":30}'
```

Telemetry should show `"echo": 42` and the angle ramping toward 30 at 30 deg/s.
If this doesn't work, COSMOS won't either — fix it here first.

## Step 4 — Install the plugin

1. Browse to `http://<cosmos>:2900/tools/admin` → Plugins tab
2. Click "Click to install plugin", choose `openc3-cosmos-steering-1.0.0.gem`
3. Set the variables:
   - `mqtt_host` — **the broker address as seen from inside the COSMOS containers**
     - broker on the COSMOS host machine → `host.docker.internal`
     - broker on another VM → that VM's IP (`192.168.1.50`)
     - `localhost` will NOT work — that's the container itself
   - `mqtt_port` — `1883`
   - `steering_target_name` — leave as `STEERING`
4. Install, then open CmdTlmServer. `STEERING_INT` should go to CONNECTED and
   the RX count should climb by 2/sec.

Optional sanity check before installing:

```bash
openc3.sh cli validate openc3-cosmos-steering-1.0.0.gem
```

## Step 5 — Two-way verification

- **Telemetry:** Packet Viewer → STEERING STATUS. COUNTER increments.
- **Screen:** Telemetry Viewer → STEERING → status.
- **Commands:** Command Sender → STEERING NOOP, set ECHO to 42, send.
  LAST_ECHO becomes 42 within half a second. Then STEERING SET_ANGLE with
  ANGLE = 30 and watch ANGLE ramp and STATE flip to SLEWING.

At that point the loop is closed and everything after this is just modeling.

---

## Troubleshooting

**Interface won't connect / stays disconnected**
Check the CmdTlmServer log messages. Most likely `mqtt_host` is unreachable from
the container. Test from inside:

```bash
docker exec -it $(docker ps -qf name=operator) sh
python3 -c "import socket; socket.create_connection(('<BROKER_IP>', 1883), 5); print('reachable')"
```

**`ModuleNotFoundError: paho`** in the COSMOS log
The MQTT interface needs paho-mqtt in the operator container. Add a
`targets/STEERING/requirements.txt` containing `paho-mqtt` and rebuild — COSMOS
installs target Python requirements at plugin install time.

**Interface connects but no telemetry**
Topic mismatch. Confirm with `mosquitto_sub -t '#' -v` that the emulator is
publishing to exactly `steering/tlm`.

**Telemetry arrives but items are all zero**
JSON key mismatch between the emulator payload and the `KEY $.name` lines in
`tlm.txt`.

**Commands don't reach the emulator**
Watch `mosquitto_sub -t steering/cmd -v` while sending from Command Sender. If
nothing appears, the interface isn't publishing — check `META TOPIC` in
`cmd.txt`. If JSON appears but the emulator ignores it, the `cmd` field name
doesn't match what the emulator expects.

## Rebuilding after edits

```bash
cd openc3-cosmos-steering
openc3.sh cli rake build VERSION=1.0.1
```

Then use the Upgrade (clock) icon on the Plugins tab. Bump the version every
time or COSMOS may not pick up the change.

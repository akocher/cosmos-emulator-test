# openc3-cosmos-steering

Minimal COSMOS plugin for a Python steering/servo emulator over MQTT.

Topics:
  steering/cmd  - COSMOS -> emulator (JSON)
  steering/tlm  - emulator -> COSMOS (JSON, 2 Hz)

Rebuild:
  openc3.sh cli rake build VERSION=1.0.1

# Safety and firmware

## Before motion

- Robot on the floor, clear space, unplugged, someone within reach. Nothing reliably detects a table edge.
- Ask the user before sending anything that moves it.
- Use a grippy surface for walking. The user's floor is slippery.
- Keep sessions short and watch the leg temperatures.

## Stopping

- Walking: `POST /gait/stop`. Actions: `POST /action/stop`. Stopping actions does **not** stop walking.
- No network command is an emergency stop, and behaviour after a lost connection is undocumented. Assume it keeps walking.
- Physical power-off is holding the back button for 3 seconds. The vendor says to do it with the robot standing so that it does not collapse.
- Cutting torque makes it drop.

## Endpoints to avoid unless the task needs them

`/motor/torque`, `/motor/mode`, `/motor/thermal-protection`, `/factory-test/*`, `/network/forget`, `/network/connect`, `/action-file/delete`

The vendor marks 99 of the 110 routes `expose_to_ai: true`, including `/ota/start`, `/ota/rollback`, `/motor/torque`, `/network/forget` and `/action-file/delete`. That flag is **not** a list of safe routes.

## Firmware

**Stay on 2.4.5.** Never call `/ota/start`, `/ota/rollback` or `/ota/server-url`, or accept an on-screen update, unless the user asks and has a recovery kit.

- Two owners reported that 2.4.8 bricked their robots, twice each. Hengbot reproduced it and blamed certain hardware batches. This robot's batch is unknown.
- One owner succeeded going 2.4.5 to 2.4.8 with auto-reboot off.
- 2.4.12: one report of constant rebooting. 2.5.5 beta: disables the distance sensor, which works here.
- Do not run Hengbot's public v2.3.6 package; it would probably downgrade this robot.
- Recovery kits come by email from support@hengbot.com. Ask for one that matches 2.4.5 before any update.

## Network and privacy

- The API has no authentication. Keep the robot on the IoT network and never forward its ports.
- Stock voice on 2.4.8 sent audio to ByteDance servers, according to an owner's capture. Not checked on 2.4.5.
- Never write passwords into this repo. Do not commit robot logs without checking them for network details.

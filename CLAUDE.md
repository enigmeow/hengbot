# Hengbot Sirius project

Programming the user's Hengbot Sirius robot dog from a Mac. It runs firmware 2.4.5 and is controlled over Wi-Fi with a local REST API.

## Quick facts

- Robot: `hengbot`, 192.168.2.152 (DHCP, may change). REST base: `http://192.168.2.152:8088/api/v1`, no authentication.
- Alive check: `curl --max-time 5 http://192.168.2.152:8088/api/v1/system/ping`
- Our program: `python3 -m sirius talk` (voice), `do "sit then shake"` (typed), `status`. Add `--simulate` for a pretend dog.
- Tests: `.venv/bin/python -m tests` (parallel). With plain `python3` the camera tests are skipped. They use the pretend dog and never contact the real one.
- Claude agent, simulated dog only: `python3 -m agent`, see [agent/README.md](agent/README.md). Do not connect it to the real dog.
- Camera (`vision/`, only watches): `.venv/bin/python -m vision background` with the mat empty, then `watch`. One live test done, dog switched off.
- Helper on the dog: a boot service at `/opt/hengbot`, see [docs/onboard.md](docs/onboard.md). Check it with `.venv/bin/python -m onboard.link` (moves nothing).
- Panel: `python3 -I tools/sirius-control-panel/sirius-panel.py 192.168.2.152`, then http://localhost:8777
- If it is unreachable, check for a VPN first: `route -n get 192.168.2.152` should say `en0`.

## Rules

- **Ask before sending anything that moves the robot.** It must be on the floor, unplugged and within the user's reach.
- **Never update, roll back or change the firmware source** unless the user asks and has a recovery kit. Owners report 2.4.8 bricking robots.
- Walking is stopped by `POST /gait/stop`, not by stopping actions. There is no network emergency stop.
- Read [docs/safety.md](docs/safety.md) before using motor, network, factory-test or delete endpoints.
- Do not use the PyPI package `hengbot-api`; it is for a retired generation.
- Never write passwords into this repo.
- Never interrupt a move with another move, and never play an action from an unknown posture. Doing both made the dog jump and fall on 2026-12-31. REST answers success even when it ignores a play request.
- Turn the camera on only when the user has agreed to that use. Never commit `recordings/`, `private/`, `action_files/` or `.env`.
- Prefer programs that work standing in place; the user's floor is slippery.

## Documentation

| Read this | For |
|---|---|
| [docs/robot.md](docs/robot.md) | This unit: version, ports, hardware |
| [docs/connect.md](docs/connect.md) | Connecting, VPN fix, Wi-Fi setup, SSH, USB |
| [docs/safety.md](docs/safety.md) | Motion, stopping, firmware, privacy |
| [docs/rest-api.md](docs/rest-api.md) | Payloads, responses, motion sequence, camera |
| [docs/rest-routes.md](docs/rest-routes.md) | All 110 routes (generated) |
| [docs/actions.md](docs/actions.md) | All 224 built-in actions (generated) |
| [docs/websocket-udp-ros.md](docs/websocket-udp-ros.md) | Other interfaces, untested here |
| [docs/control-program.md](docs/control-program.md) | Our own program in `sirius/`: use, design, adding commands |
| [docs/vision-plan.md](docs/vision-plan.md) | Watching the dog with a camera: plan, setup, stages (`vision/`) |
| [docs/onboard.md](docs/onboard.md) | Our helper on the dog: design, install, update, remove (`onboard/`) |
| [docs/control-panel.md](docs/control-panel.md) | Running the panel; what its buttons really do |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Symptoms and fixes |
| [docs/ecosystem.md](docs/ecosystem.md) | SDKs, projects, community, vendor docs |
| [docs/verification-log.md](docs/verification-log.md) | What was tested, open questions, next steps |
| [reports/](reports/) | Sourced research report |
| [research_notes/](research_notes/) | Raw notes behind the report |

Raw snapshots from the robot are in `docs/robot/`. `python3 tools/gen_docs.py` rebuilds the two generated pages offline.

## Keeping this current

- After testing something on the robot, add a dated entry to `docs/verification-log.md` and correct the page it affects.
- Keep facts seen on this robot separate from owner reports and vendor claims.
- After a firmware change, save new snapshots, update `FIRMWARE` in `tools/gen_docs.py`, and rerun it and the contract test.

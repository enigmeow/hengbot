# Control panel

`tools/sirius-control-panel/` is [dspeers/sirius-control-panel](https://github.com/dspeers/sirius-control-panel), MIT, commit 1d162092 (2026-07-19), unmodified. Its source was read in full on 2026-12-31: standard library only, no unexpected network destinations.

```bash
python3 -I tools/sirius-control-panel/sirius-panel.py 192.168.2.152
# then open http://localhost:8777; Ctrl-C to stop
```

It listens on 127.0.0.1 only, but has no password or origin check. Stop it when finished.

## What controls do beyond their label

| Control | Effect |
|---|---|
| Opening the page | Turns on vision detection and calls `/ota/check`, which times out |
| Any movement, pose or action | Pauses autonomy first |
| Autonomous toggle | Sets both behaviour pause and random actions |
| Wake | Full torque, stands up, then ground mode with autonomous roaming |
| Sleep | Pauses autonomy, lies down, camera off, torque left at 200. Use Wake to restore |
| Recover left / right | Side-tip recovery at full torque; not for upside-down |
| Releasing a drive button | Sends gait stop. If Wi-Fi drops, the stop may not arrive |
| Charging detected | Forces desktop mode |

Known gaps: the firmware label stays blank, and the voice section needs the separate `sirius-voice-bridge` project, which is not installed.

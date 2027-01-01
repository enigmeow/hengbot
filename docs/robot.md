# This robot

Observed on 2026-12-31 and 2027-01-01 unless marked otherwise.

## Identity

| Item | Value |
|---|---|
| Product | Hengbot Sirius (model RB01-B in the FCC filing) |
| Firmware | 2.4.5, installed 2026-07-02 over 2.3.8 |
| ESP32 (joint controller) firmware | 2.5.9 |
| Hostname | `hengbot` |
| Address | 192.168.2.152, by DHCP on the IoT Wi-Fi (VLAN 2, 192.168.2.0/24). May change. |
| Update channel | `default` |
| Computer | Hobot X3 CM (the RDK X3 family), aarch64, 4 cores, 3.8 GiB RAM |
| System | Ubuntu 22.04.4, kernel 4.14.87 |
| Storage | 29 GB, about 19 GB free; no swap |
| Python on the robot | 3.10.12 |
| Load | 14.7 on 4 cores about 14 minutes after boot, 13.5% CPU idle in one 3-second sample |
| Clock | Synced over NTP; time zone Asia/Shanghai, so log times are 14 hours ahead of US Central (standard time) |
| Edition, hardware batch | Unknown |

How the version was found: `GET /api/v1/logs/ota_update_node`. The log ends with "Current version: 2.4.5" and shows no later install.

## Ports

| Port | State | Use |
|---|---|---|
| 8088 | open | REST API, `/api/v1` |
| 8765 | open | WebSocket commands and events (not yet used here) |
| 8080 | open | MJPEG camera, `/video_stream` |
| 22 | open | SSH, OpenSSH 8.9p1 on Ubuntu; root login works |
| 8766 | closed from the network | The robot's log shows its WebRTC streamer on 127.0.0.1:8766 |
| 5173, 10710 | closed | Hotspot web UI; retired v1.0 API |
| UDP 8768 | not tested | Owner-reported pose and LED streaming |

## Hardware (vendor and press figures, not measured)

- About 1 kg, 14 joints: three per leg, two in the head
- D-Robotics RDK X3 computer, up to 5 TOPS, quad Cortex-A53; Ubuntu 22.04 and ROS 2 Humble
- ESP32 joint controller
- 2,250 mAh removable battery (the robot also reports a capacity of 2.25), 40 to 60 minutes active
- 8 MP camera, microphones, speaker, 1.8-inch face screen (both measured: [screen-and-mic.md](screen-and-mic.md)), 4x4 distance sensor, 6-axis IMU
- USB-C: tail is charging/data (30 W or more USB-PD); two head ports are debug/expansion, with no source saying which is which

Spec conflicts between sources are in the [report](../reports/Hengbot%20Sirius%20programming%20guide.md).

## Programs on the robot

Seen over SSH by a second Claude session on 2026-12-31, at one moment only.

- `core_api_node` serves ports 8088, 8080 and 8765. `user_interface` serves UDP 8768.
- `ffplay` holds UDP 9000, 9001 and the speaker. It is probably the player of the vendor's sound program `wmix_audio_player_node` (inferred).
- `picoclaw` and `picoclaw_bridge` run all the time. From its name and the `/skill/*` routes, picoclaw is probably the vendor's AI agent (inferred).
- Busiest, as a share of one core: `core_api_node` 35%, `action_player` 23%, `modbus_driver` 22%, `control_node` 22%, `picoclaw_bridge` 18%. There is probably little room for heavy work on the robot itself, so ours runs on the Mac.
- `/root/run.sh` sets files under `/root` to mode 755, except hidden ones. When it runs is unknown.

The vendor's list of programs and their start order is `/root/sirius_ros2/launch/node_launch_sequence.yaml`, 33 entries: screen, motors, actions, walking, sensors, LEDs, sound, camera, network, Bluetooth, updater and AI. `ros2_launch.service` starts them.

## What we added to the robot

Nothing of the vendor's was edited. [onboard.md](onboard.md) says how to remove each of our services.

| Added | What |
|---|---|
| `/opt/hengbot` | Checkout of this repo |
| `sirius-helper.service` | Our helper, starts at boot |
| `sirius-quiet.service` | Quiet radio, only during our sessions |
| `/etc/chrony/conf.d/sirius-time.conf`, `/usr/local/sbin/ntpdate` | Time only from Cloudflare |
| `sirius-trim.conf`, `sirius-rescue.service` | Leave out ten vendor programs, and the way back in without Wi-Fi |
| `dogbot.service`, user `claude`, `/home/claude` | Claude Code on the dog, starts at boot |
| `tmux` | The only package added |

## After a start

Seen on 2027-01-01, one reboot each:

- Answers pings after about 1 minute. Our helper starts after 6 s and dogbot after 32 s; dogbot can be reached within 2 minutes.
- Logging in takes longest in the first 2 minutes, because all 33 programs start at once (load above 20 on 4 cores).
- The hotspot and Bluetooth come back on.

## Files in `/root`

Listed read-only over SSH on 2026-12-31; contents not opened except `VERSION` (2.4.5).

- `sirius_ros2/`: `config`, `install`, `launch`
- `material/`: `actions`, `audio`, `gif`, `image`, `lottie`, `sequences`, `uploads`
- `esp32_burn/`: from its name, probably for flashing the joint controller. Do not run anything in it
- `cyclonedds.xml`: ROS 2 uses CycloneDDS
- Also `config.cfg`, `drivers`, `models`, `nats_jetstream`, `run.sh`, `system_configs_source`, `tools`, `README.md`

## Behaviour seen here

- The user drove it with the control panel and said it works great.
- It does not walk well on the user's slippery floor.
- Leg temperatures read 30 °C at first contact and 34 to 35 °C after driving.
- Battery fell from 95% to 86% over the first session.

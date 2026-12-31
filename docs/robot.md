# This robot

Observed on 2026-12-31 unless marked otherwise.

## Identity

| Item | Value |
|---|---|
| Product | Hengbot Sirius (model RB01-B in the FCC filing) |
| Firmware | 2.4.5, installed 2026-07-02 over 2.3.8 |
| ESP32 (joint controller) firmware | 2.5.9 |
| Hostname | `hengbot` |
| Address | 192.168.2.152, by DHCP on the IoT Wi-Fi (VLAN 2, 192.168.2.0/24). May change. |
| Update channel | `default` |
| Clock | Synced over NTP; time zone Asia/Shanghai, so log times are 14 hours ahead of US Central (standard time) |
| Edition, hardware batch | Unknown |

How the version was found: `GET /api/v1/logs/ota_update_node`. The log ends with "Current version: 2.4.5" and shows no later install.

## Ports

| Port | State | Use |
|---|---|---|
| 8088 | open | REST API, `/api/v1` |
| 8765 | open | WebSocket commands and events (not yet used here) |
| 8080 | open | MJPEG camera, `/video_stream` |
| 22 | open | SSH, OpenSSH 8.9p1 on Ubuntu (login not tried) |
| 8766 | closed from the network | The robot's log shows its WebRTC streamer on 127.0.0.1:8766 |
| 5173, 10710 | closed | Hotspot web UI; retired v1.0 API |
| UDP 8768 | not tested | Owner-reported pose and LED streaming |

## Hardware (vendor and press figures, not measured)

- About 1 kg, 14 joints: three per leg, two in the head
- D-Robotics RDK X3 computer, up to 5 TOPS, quad Cortex-A53; Ubuntu 22.04 and ROS 2 Humble
- ESP32 joint controller
- 2,250 mAh removable battery (the robot also reports a capacity of 2.25), 40 to 60 minutes active
- 8 MP camera, microphones, speaker, 1.8-inch face screen, 4x4 distance sensor, 6-axis IMU
- USB-C: tail is charging/data (30 W or more USB-PD); two head ports are debug/expansion, with no source saying which is which

Spec conflicts between sources are in the [report](../reports/Hengbot%20Sirius%20programming%20guide.md).

## Behaviour seen here

- The user drove it with the control panel and said it works great.
- It does not walk well on the user's slippery floor.
- Leg temperatures read 30 °C at first contact and 34 to 35 °C after driving.
- Battery fell from 95% to 86% over the first session.

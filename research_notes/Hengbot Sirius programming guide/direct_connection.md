# Connecting directly to a Hengbot Sirius, and what runs onboard

Research date: 2026-12-31. Desk research only: no robot was contacted and no downloaded code was run.

**Evidence labels**
- **[Vendor doc]**: written by Hengbot, or read directly from files Hengbot distributes.
- **[Owner-verified]**: an independent owner says they measured it on a physical robot.
- **[Owner report]**: an owner claim with less evidence.
- **[Inference]**: my conclusion.

**Main sources, short names**
- **Usage Manual** = `260228_Product Usage Manual.pdf`, in the public [Sirius Data Guide zip](https://drive.google.com/file/d/1y1ZtOIzrn7zwwgvmv3KaYHqiSp0B1uri/view) (1.27 GB; firmware v2.3.2 era), linked from [Kickstarter Update #13, 2026-03-09](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4630429).
- **OTA package** = [260304_upgrade_bag.zip](https://drive.google.com/file/d/1YslVipcMqsm70vm25sWsVdWt09OGthaG/view) (82 MB; firmware v2.3.6), linked from the same update. I read its scripts and configs as text.
- **FCC manual** = [printed user manual in FCC filing 2BZDU-RB01-B, 2026-12-04](https://fccid.io/2BZDU-RB01-B/User-Manual/Users-Manual-9873764).
- **Dev kit** = [PHCsubOceana/sirius-dev-kit](https://github.com/PHCsubOceana/sirius-dev-kit) (unofficial, by explorations360; tested on 2.5.0 and 2.5.5 beta, July to December 2026).

**Two warnings for the report writer**
1. **The protocol changes with firmware.** Establish the robot's version first. Details below apply only to the versions stated.
2. **"Sirius" docs mix two generations.** The older "Sparky" / Sirius v1.0 robot used `ws://<IP>:10710/getjson` and the `hengbot-api` Python package. Hengbot has retired that protocol for current robots.

**Credentials policy in these notes:** values are not reproduced. The notes say which credentials exist and where the vendor documents them.

---

## 1. Which physical and wireless interfaces exist, and what is each for?

### Takeaway
There are three USB-C ports: one at the tail (charging/data) and two on the back of the head (debugging/expansion). Wi-Fi is the only computer-connection path with published steps. I found no vendor or owner instructions for a USB console, ADB or USB networking.

### Cited Findings
- [Vendor doc] Tail: "USB-C charging/data port". Head: "2× USB-C ports (for debugging/expansion)". Back: power button and status LED. Belly: removable battery. — [FCC manual p.3](https://fccid.io/2BZDU-RB01-B/User-Manual/Users-Manual-9873764)
- One head port is for debugging and the other for peripheral expansion (2025-08-04; the article does not say which is which). — [CNX Software](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/)
- [Vendor doc] Charge through the tail port with USB-PD 30 W or higher; roughly 60 minutes from 0 to 100%. — [FCC manual p.4](https://fccid.io/2BZDU-RB01-B/User-Manual/Users-Manual-9873764)
- [Vendor doc] The Usage Manual recommends leaving the rear cable plugged in during long programming or debugging sessions, for power. — [Usage Manual §3.1](https://drive.google.com/file/d/1y1ZtOIzrn7zwwgvmv3KaYHqiSp0B1uri/view)
- [Vendor doc] Wi-Fi 2.4/5 GHz and Bluetooth 4.2. — [FCC manual p.7](https://fccid.io/2BZDU-RB01-B/User-Manual/Users-Manual-9873764)
- [Vendor doc] Wi-Fi works as a client on your network or as the robot's own hotspot. Hotspot, Bluetooth and Face Detection are toggled on the face screen under **Setting**. — [Usage Manual §5.2.2, §5.3.1](https://drive.google.com/file/d/1y1ZtOIzrn7zwwgvmv3KaYHqiSp0B1uri/view)
- [Vendor doc] Bluetooth's documented use is the game controller. — [Usage Manual §5.4](https://drive.google.com/file/d/1y1ZtOIzrn7zwwgvmv3KaYHqiSp0B1uri/view)
- [Owner-verified] Vendor release notes transcribed by an owner say 2.4.5 added a Bluetooth interaction channel, and beta 2.5.4 added network provisioning by QR, SoftAP or BLE. — [Dev kit changelog](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/firmware-changelog-fr.md)
- [Owner-verified] Internal serial link: the Linux computer talks to an ESP32 body controller on `/dev/ttyUSB0` at 1 Mbit/s 8N1, using a proprietary protocol called SLP 1.2. **This device path is inside the robot, not on your Mac.** — [Dev kit ToF investigation, 2026-09-01](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_tof_coupe.md)
- [Vendor doc] Update #13 refers to manual flashing "for those familiar with esptool and serial debugging". — [Kickstarter Update #13](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4630429)

### Inferences
- `esptool` is an ESP32 flashing tool, so Update #13 implies that some USB/serial route to the ESP32 exists. The readme actually shipped in the package describes only the network method, so the port, baud rate and procedure remain undocumented.

### Gaps
- Not found: which head port is debug; what USB device appears on a Mac; whether the tail port enumerates as data; any UART pinout or baud rate for a Linux console.
- Do not fill these gaps with generic RDK X3 board instructions. Nothing found confirms they apply to Sirius.

---

## 2. What access paths are documented (SSH, ADB, serial, web, WebSocket)? Are default credentials published?

### Takeaway
Over Wi-Fi the robot exposes a web interface, a WebSocket API, a REST API, UDP, camera endpoints and root SSH. Hengbot's own macOS update tool uses root SSH on port 22. The local APIs have no authentication. No ADB path was found.

### Address and port reference

| Path | Address | Purpose | Evidence |
|---|---|---|---|
| Web UI, hotspot mode | `http://192.168.233.1:5173` | Vendor control/debug pages | [Vendor doc] [Usage Manual §5.3.1](https://drive.google.com/file/d/1y1ZtOIzrn7zwwgvmv3KaYHqiSp0B1uri/view) |
| Web UI, LAN mode | `http://<IP>:8765` | Landing page with a button to the web tools | [Vendor doc] same section. Conflict: on newer firmware an owner says 8765 is WebSocket only and shows nothing readable in a browser ([explorations360](https://explorations360.com/en/sirius)) |
| WebSocket | `ws://<IP>:8765/?audience=web` | Main command and event channel | [Vendor doc] port in OTA package `web_bridge_config.yaml`; [Owner-verified] [Dev kit API reference](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md) |
| REST | `http://<IP>:8088/api/v1/...` | Actions, sensors, settings, logs | [Vendor doc] port in OTA package `node_launch_sequence.yaml`; [Owner-verified] [control panel](https://github.com/dspeers/sirius-control-panel) |
| WebRTC signalling | `ws://<IP>:8766` | Camera on newer firmware | [Owner-verified] [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit) |
| MJPEG | `http://<IP>:8080/video_stream` | Simple camera stream | [Owner report] [control panel](https://github.com/dspeers/sirius-control-panel); the Dev kit marks it unconfirmed on its machine |
| UDP | `<IP>:8768` | Pose streaming and LEDs | [Owner-verified] only UDP port open on 2.5.0 ([Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md)) |
| SSH | `root@<IP>`, port 22 | Shell, ROS 2, deployment | [Vendor doc] OTA package `manual_ota_deploy.py`; [Owner-verified] Dev kit |
| Vendor-hosted console | `http://8.163.38.44:8082/connect?robot=<IP>` | Vendor web tools; page then opens a WebSocket to the robot | [Owner-verified] [explorations360](https://explorations360.com/en/sirius). Not an address I found in vendor docs |
| Retired v1.0 API | `ws://<IP>:10710/getjson` | Old generation only | [Vendor doc] [retirement notice](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/deploy_your_site.md) |

### Connecting from a Mac

**Path A: robot hotspot, no router needed [Vendor doc]**
1. On the face screen open **Setting** and turn on **Hotspot**.
2. Join Wi-Fi network `sirius_xx` (random suffix). The default password is printed in Usage Manual §5.3.1.
3. Browse to `http://192.168.233.1:5173`.
4. If the network is not visible, turn Hotspot off and on again (Usage Manual §6).

Source: [Usage Manual](https://drive.google.com/file/d/1y1ZtOIzrn7zwwgvmv3KaYHqiSp0B1uri/view)

**Path B: same Wi-Fi network [Vendor doc for steps 1-2]**
1. Provision Wi-Fi by QR code (section 4).
2. Read the IP address on the face screen under **Connection**.
3. First check, on REST-capable firmware: `curl http://<IP>:8088/api/v1/system/ping`. An owner documents that this returns a `pong` and says it needs firmware 2.4.5 or newer. — [control panel](https://github.com/dspeers/sirius-control-panel)
4. List what this firmware offers: `GET http://<IP>:8088/api/v1/openapi-map`. It returned 125 routes on 2.5.5. — [Dev kit API check, 2026-09-01](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_api_v1.md)

**Path C: SSH [Vendor tool; owner-verified commands]**
```bash
ssh root@<ROBOT_IP>
source /opt/ros/humble/setup.bash
source /root/sirius_ros2/install/setup.bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
[ -f /root/cyclonedds.xml ] && export CYCLONEDDS_URI=file:///root/cyclonedds.xml
ros2 node list
```
- Without the `RMW_IMPLEMENTATION` line, `ros2 node list` comes back empty. — [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit)
- The Dev kit's tracking guide also sets `ROS_DOMAIN_ID=33` and `ROS_LOCALHOST_ONLY=1`. The voice-bridge author reports domain 37. Read the value on your own robot. — [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/tool/README_suivi_cible.md); [voice bridge runbook](https://github.com/dspeers/sirius-voice-bridge/blob/main/RUNBOOK.md)
- Owners install an SSH key by appending a public key to `~/.ssh/authorized_keys`. — [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/tool/README_suivi_cible.md)

### WebSocket message format [Owner-verified]
```json
{"type":"request","request_type":"USER_GET_ROBOT_MODE","request_id":"r1","data":{}}
```
- 2.5.x: mostly UPPERCASE names. Five movement commands exist only in lowercase: `gait_control`, `gait_step_move`, `attitude_control`, `self_recover`, `set_motion_mode`. — [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit)
- 2.4.3: lowercase names only; uppercase names were rejected. — [sirius-android](https://github.com/phichua/sirius-android)
- Speeds are fractions from -1 to 1, not m/s. The robot ships in `desktop` mode, which restricts walking; `ground` releases it. Use action priority 5, or autonomous behaviour overrides you. — [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit)
- After power-on, one physical swipe up on the face screen is needed before remote control works. — [Dev kit API reference §8](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md)

### Credentials
- **Hotspot:** [Vendor doc] the default is published to owners in Usage Manual §5.3.1 and in the Blender guide in the same zip.
- **Root SSH:** [Vendor doc] no manual I read gives owners a root password. The vendor's public update tool logs in as `root` with a credential built into the script. — [OTA package](https://drive.google.com/file/d/1YslVipcMqsm70vm25sWsVdWt09OGthaG/view)
- [Owner report] That password is the same on every factory unit; the author advises changing it with `passwd`, and warns that vendor update tools expect the original. — [explorations360](https://explorations360.com/en/sirius)
- [Owner report] Owners have asked publicly how to get root access. A commenter posted what they say are the root and beta-channel passwords. Unverified, and not reproduced here. — [voice-bridge issues #2 and #3](https://github.com/dspeers/sirius-voice-bridge/issues)
- **Beta firmware channel:** password-protected on Hengbot's side. — [Dev kit changelog](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/firmware-changelog-fr.md)

### Inferences
- For an owner, the cleanest routes to root access are asking support@hengbot.com, or using the vendor's own tool, which logs in without the user supplying a password.
- An SSH key added before changing the password would keep shell access independent of the password.

### Gaps
- No Sirius-specific ADB or USB serial console instructions found.
- Whether port 5173 also answers in LAN mode: the explorations360 author had not verified it.

---

## 3. What is the onboard OS, SoC and software stack? Can users run their own code?

### Takeaway
The head contains a D-Robotics RDK X3 running Ubuntu 22.04 and ROS 2 Humble as root. A separate ESP32 in the body runs the joints. Owners do run their own Python onboard over SSH.

### Cited Findings
- [Vendor partner claim, 2025-07-11] "Brain" is the RDK X3, up to 5 TOPS. — [D-Robotics](https://en.d-robotics.cc/blog/hengbot-launches-sirius-on-kickstarter-a-programmable-robotic-dog-with-d-robotics-rdk-x3-as-its-brain-for-consumers)
- [Vendor doc] The onboard README has an RDK X3 setup section and specifies Ubuntu 22.04 with ROS 2 Humble. — [OTA package](https://drive.google.com/file/d/1YslVipcMqsm70vm25sWsVdWt09OGthaG/view), `sirius_ros2/README.md`
- CPU quad-core Cortex-A53 at 1.2-1.5 GHz. RAM and storage were listed as "TBD". — [CNX Software, 2025-08-04](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/)
- [Vendor doc] Software lives in `/root/sirius_ros2`, action files in `/root/material`, version in `/root/VERSION`. It starts through `ros2_launch.service`, running as root with automatic restart. — OTA package (manifest and service file)
- [Vendor doc] Boot script `/root/run.sh` sets every non-hidden file under `/root` to mode 755. — OTA package (v2.3.6)
- [Owner-verified] ESP32 firmware 3.50.3, 14 joints, 250 Hz command rate. — [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_tof_coupe.md)
- [Owner-verified] 29-31 ROS nodes and about 130 topics. — [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit)
- [Owner-verified] Running custom code onboard: `scp deambulation.py root@<IP>:/root/`, then `python3 /root/deambulation.py --service`. — [Dev kit tool README](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/tool/README.md)
- [Owner-verified] On 2.5.5 the REST API also lists routes for deploying "skills" and saving behaviour trees. — [Dev kit API check](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_api_v1.md)
- The EDU tier was sold as adding ROS 2 C/C++ and Python access. — [CNX Software](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/)

### Mac compatibility of existing tools
- **Vendor OTA tool:** has a macOS launcher; needs Python 3 and installs `paramiko` and `flask`. — OTA package
- **sirius-control-panel:** Python standard library only. Run `python3 sirius-panel.py <IP>`, open `http://localhost:8777`. — [repo](https://github.com/dspeers/sirius-control-panel)
- **sirius-voice-bridge:** built for Apple Silicon Macs. — [repo](https://github.com/dspeers/sirius-voice-bridge)
- **Dev kit / Studio 360:** Windows launchers. The Python bridge is described as platform-independent but untested elsewhere. Includes a simulator. — [repo](https://github.com/PHCsubOceana/sirius-dev-kit)
- **Blender motion editing:** the vendor guide lists Windows/Linux and Blender 4.3.2, not macOS. — [Sirius Data Guide](https://drive.google.com/file/d/1y1ZtOIzrn7zwwgvmv3KaYHqiSp0B1uri/view)
- **`pip install hengbot-api`:** last release 0.1.4, 2024-11-28; hard-coded to port 10710, so not for current robots. — [PyPI](https://pypi.org/project/hengbot-api/); [source](https://github.com/Hengbot-Dynamics/hengbot-api/blob/main/hengbot_api/sparky.py)

### Inferences
- Because the stack runs as root on an ordinary Ubuntu system, EDU and non-EDU units may differ mainly in support and materials. I found no source comparing them on the wire.

### Gaps
- RAM, storage size, partition layout and any secure-boot state were not found.

---

## 4. Setup, pairing, Wi-Fi, updates, factory reset, recovery, and offline use

### Takeaway
Wi-Fi is provisioned by showing the robot a QR code; updates run from the face menu, the web UI or a computer tool. Rollback is documented. No factory-reset procedure was found. Local control works without the cloud, but stock voice AI needs a network.

### Cited Findings

**Power [Vendor doc]**
- On: hold the back button 3 s. Off: hold 3 s, with the robot standing so it does not collapse.
- Forced reboot: hold 5 s, release, then hold 3 s again. — [FCC manual p.4](https://fccid.io/2BZDU-RB01-B/User-Manual/Users-Manual-9873764)

**Wi-Fi provisioning [Vendor doc]** — [Usage Manual §3.3](https://drive.google.com/file/d/1y1ZtOIzrn7zwwgvmv3KaYHqiSp0B1uri/view)
1. Make a Wi-Fi QR code containing the network name and password.
2. Swipe left on the face screen to open the menu, then tap **Network** (also called "Network Config").
3. Hold the QR code in front of the robot's camera.
4. Confirm the IP address under **Connection**.
- Menu gestures vary by firmware: v260304 changed swipe-down to swipe-left ([Update #13](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4630429)); 2.4.7 made swipe-up unlock and swipe-down sleep; 2.5.2 made a long press open the menu ([Dev kit changelog](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/firmware-changelog-fr.md)).

**Controller pairing [Vendor doc]**
- Hold the controller's power button near the robot until it flashes blue; solid blue means connected. — Usage Manual §5.4

**Updates [Vendor doc]**
- On the robot: menu, **System**, **Check for Updates**, **Confirm**. The first update can take up to 60 minutes; keep the charger connected. — Usage Manual §4
- From a Mac: run the package's macOS launcher, open `http://127.0.0.1:8089`, enter the robot's IP, click **Add**, then **Start OTA Upgrade**. The tool copies the package over SSH, stops the ROS service, overwrites files and reboots. — [OTA package](https://drive.google.com/file/d/1YslVipcMqsm70vm25sWsVdWt09OGthaG/view)
- **Downgrade hazard:** that package is v2.3.6, older than the 2.4.x and 2.5.x releases. Do not run it on a newer robot just to gain access. [Inference from version numbers]
- The tool's optional "Scan" button probes a whole subnet with SSH logins. Entering the IP manually avoids that. — `manual_ota_deploy.py`

**Firmware versions**
- Latest stable 2.4.8 (2026-07-17); beta 2.5.5 (2026-08-03). Still current on the author's robot when rechecked 2026-12-30. — [explorations360](https://explorations360.com/en/sirius)
- [Vendor claim] 3.0.x was targeted for 2026-11-05 to 11-12. — [Kickstarter Update #16, 2026-10-22](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4836085). I found no evidence that it shipped.
- [Owner-verified] 2.5.5 disables the distance sensor. — [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit)
- [Owner report] Beta updates failed at about 70% because of a 600 s timeout. On 2026-12-30 the vendor's update server did not respond. — [explorations360](https://explorations360.com/en/sirius)

**Recovery**
- [Vendor doc] A failed update rolls back automatically, and the web UI offers manual rollback. — Usage Manual §4.3, §5.3.6
- [Vendor doc] v2.3.6 keeps up to three backups in `/root/.ota_backup`. — OTA package `ota_config.yaml`
- [Vendor doc] The March 2026 repair release targeted robots left with a lit backlight but no response after a failed OTA. — [Update #13](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4630429)

**Offline use**
- [Vendor doc] Hotspot mode needs no router. AI voice is marked "Network Required". — Usage Manual §5.2-5.3
- [Owner-verified] The Android app and control panel work over the LAN with no cloud. — [sirius-android](https://github.com/phichua/sirius-android); [control panel](https://github.com/dspeers/sirius-control-panel)
- [Owner report] Voice can be moved to local Whisper and a local LLM. — [voice bridge](https://github.com/dspeers/sirius-voice-bridge)

### Gaps
- No factory-reset steps in the Usage Manual, FCC manual or public docs. The support page draft says to ask support about "device reset".
- No image or procedure for reflashing the head computer from scratch was found.

---

## 5. What do the companion app and desktop software do? Local or cloud?

### Takeaway
As of the latest vendor statement (2026-10-22) the current-hardware app had not reached app stores. The working vendor interface is the browser console, which controls the robot directly over the local network. Newer firmware adds an internet-reachable path.

### Cited Findings
- [Vendor doc, 2026-03-09] The then-current app was incompatible with the new hardware because of a different chip architecture. — [Update #13](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4630429)
- [Vendor claim, 2026-10-22] Android and iOS features would launch with 3.0.x, usable before store release; Android first, iOS later. — [Update #16](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4836085)
- My 2026-12-31 searches of the US App Store API and Google Play for "hengbot" returned no Hengbot app.
- [Vendor doc] Web console functions: action upload, download and playback; autonomous-mode and face-detection switches; live camera; firmware upgrade and rollback; gait debugging with a virtual joystick. — Usage Manual §5.3
- [Vendor doc] The v2.3.6 manifest says the web front end was moved to a server. — OTA package `manifest.json`
- [Owner-verified] The hosted page then connects from your browser straight to the robot on port 8765. — [explorations360](https://explorations360.com/en/sirius)
- [Owner-verified] Beta 2.5.4 release notes list app remote control with device binding, WebRTC with TURN, and MQTT. — [Dev kit changelog](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/firmware-changelog-fr.md)
- Unofficial Android app for firmware 2.4.3, talking directly to the robot. — [sirius-android](https://github.com/phichua/sirius-android)
- "Sirius Creator Studio Pro" was advertised for LEDs, expressions, taught movements and chatbot behaviour. — [CNX Software](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/)

### Inferences
- If the vendor-hosted console is down, the robot's own hotspot page may be the fallback, but the manifest note raises the question of whether newer firmware still serves it. An owner reports it does; test it on the actual unit.

### Gaps
- No download page for a native macOS or Windows Creator Studio was found.
- The current documentation portal, [user.hengbot.com](https://user.hengbot.com/en/heng-docs/intro), returned a maintenance page on 2026-12-31 saying service should resume January 2. **Recheck it first:** Hengbot calls it the current docs site.

---

## 6. Security, privacy, FCC and teardown findings

### Takeaway
Treat the robot as an unauthenticated root-capable computer on your network. An FCC filing dated 2026-12-04 has public internal photos. No formal security audit was found.

### Cited Findings

**Security**
- [Vendor doc] The v2.3.6 WebSocket config sets `enable_authentication: false`, allows all origins and binds to `0.0.0.0`. — OTA package `web_bridge_config.yaml`
- [Owner-verified] Any device on the same network can drive the robot and read the Wi-Fi name, MAC and IP address. — [explorations360](https://explorations360.com/en/sirius)
- [Vendor doc] v2.3.6 update servers are plain-HTTP addresses with checksum verification enabled; MQTT is configured for port 1883 with SSL off. — OTA package configs
- [Vendor doc] Hengbot says never to expose the robot's local ports to the internet, and that a network stop command is not an emergency stop. — [vendor notice](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/deploy_your_site.md)

**Privacy**
- [Owner-verified] On 2.4.8, stock speech recognition streamed audio to ByteDance/Volcano (`openspeech.bytedance.com`). An owner redirected it with a self-made certificate, reporting no certificate pinning. — [voice bridge protocol notes](https://github.com/dspeers/sirius-voice-bridge/blob/main/PROTOCOL.md)
- [Owner-verified] REST routes on 2.5.5 include audio-recording control. — [Dev kit API check](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_api_v1.md)
- A draft privacy notice dated 2026-10-23 says AI requests may send voice, images and text to third-party servers. It sits in a website preview repo whose link to Hengbot I could not confirm. — [preview repo](https://github.com/Perry-Dzip/hengbot-sirius-site-preview)

**FCC**
- FCC ID **2BZDU-RB01-B**, model RB01-B, "Hengbot Sirius", granted 2026-12-04 to Hengzhi Future (Chongqing) Innovation Technology Co., Ltd. Bands: 2402-2480, 2412-2462, 5180-5240, 5260-5320, 5500-5700 and 5745-5825 MHz. — [filing](https://fccid.io/2BZDURB01B)
- Internal photos show two main boards: a head board with two USB-C connectors and its own Wi-Fi/Bluetooth antenna, and a body board with a shielded radio module and an antenna labelled "BT+2.4G WIFI". — [internal photos](https://fccid.io/2BZDU-RB01-B/Internal-Photos/Internal-Photos-9873705)
- Schematics, block diagram, parts list and software-security exhibits are listed but not public. — [filing](https://fccid.io/2BZDURB01B)

**Reviews**
- Gizmodo (2025-07-05) could not get a demo unit onto Wi-Fi. — [Gizmodo](https://gizmodo.com/this-robot-dog-is-as-good-at-walking-as-i-am-at-being-a-robot-dog-2000623865)

### Inferences
- The body board's radio module is probably the ESP32, so the robot likely has two separate radios. The photos do not label the chip.
- Sensible precautions: an isolated or guest network, a changed root password, no port forwarding, and the robot on the floor in clear space before any motion command.

### Gaps
- No CVE, formal penetration test or independent teardown article was found.

---

## 7. Search coverage and limits

### Takeaway
Coverage is strong for firmware 2.3.6 to 2.5.5, and weak for 3.0.x and for USB.

### Cited Findings
- Checked: web search; GitHub repositories, code and issues; Hengbot's GitHub organisation; hengbot.com; Kickstarter updates #7, #13, #15 and #16; both public Google Drive packages; FCC filing; PyPI; App Store and Google Play searches; explorations360.

### Gaps
- Not read: the 1,491 Kickstarter comments, Facebook and Discord groups, and YouTube videos.
- [sirius-backers.freeforums.net](https://sirius-backers.freeforums.net/) refused an automated fetch (HTTP 406).
- The Wayback Machine refused my request (HTTP 429), so archived copies of user.hengbot.com were not checked.
- The FCC manual's later pages (LED charts) were not read in full.
- Owner findings come mainly from three developers with a few robots. Behaviour may differ on other units.

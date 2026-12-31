# Connect your Sirius over Wi-Fi first

Your Sirius can be programmed from a Mac over Wi-Fi, but the correct protocol depends on its firmware, so **read the version before installing, updating or running anything**. The only computer connection with published steps is Wi-Fi; I found no instructions for programming over USB from a Mac. On firmware 2.4.5 or newer, start with the local REST API on port 8088. On 2.4.3, use lowercase WebSocket commands on port 8765; on 2.5.x, use mostly uppercase ones. The obvious official SDK, `hengbot-api` on PyPI, targets a retired generation and should be skipped. The best current material comes from three independent developers on GitHub, not from Hengbot. **Do not accept a firmware update yet**: owners report that 2.4.8 bricked their robots. Your robot has since been checked: it runs 2.4.5 (see the next section). Every code sample I assembled is still untested.

I separate three kinds of evidence. "Hengbot says" means a vendor claim or vendor file. "An owner reports" means an independent owner's account that I did not reproduce. "Inference" marks my own conclusion. Research was done on 2026-12-31. Kickstarter comment dates are approximate because the site shows only relative dates.

## Verified on your robot, 2026-12-31

Added after the desk research. Where this section differs from the rest of the report, trust this section.

- **Firmware is 2.4.5**, read from the robot's own update log, which shows it moving from 2.3.8 on 2026-07-02. Use the REST route and `sirius-control-panel`.
- **Open ports:** 8088 (REST), 8765 (WebSocket), 8080 (MJPEG) and 22 (SSH). **Closed:** 8766, 5173 and 10710.
- **REST offers 110 routes** and answers without a password. The distance sensor and IMU return data.
- **`sirius-control-panel` works.** You drove the robot with it; walking on a slippery floor was poor.
- **`/ota/check` does not return the version**, because Hengbot's update server timed out. Use `GET /api/v1/logs/ota_update_node`.
- **The charging flag is wrong.** It says "CHARGING" while the battery drains. A negative `current` means discharging.
- **Still unknown:** edition, hardware batch, pose units and WebSocket command-name case.

## Read these five warnings before powering on

1. **Do not accept a firmware update until you have recorded the current version and have a recovery route.** Around July 2026 one backer wrote that "the 2.4.8 update essentially bricked my robot", and a second owner's robot froze. Both recovered to 2.3.6 with a repair kit emailed by Hengbot, updated to 2.4.8 again, and bricked again. Hengbot reportedly reproduced the fault and blamed certain hardware batches. One owner did succeed by installing 2.4.5 first, then 2.4.8 with auto-reboot off, and another reported continuous rebooting on 2.4.12 ([Kickstarter comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)).
2. **Do not run the public v2.3.6 update package on a newer robot.** Hengbot published it in March 2026 as a repair release ([Update #13](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4630429)). It would overwrite 2.4.x or 2.5.x software with older files (inference from the version numbers and how the tool works).
3. **There is no network emergency stop.** Hengbot says a network stop is not an emergency stop. It also says `ACTION_STOP_ALL` does not stop walking; `GAIT_STOP` does ([vendor notice](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/deploy_your_site.md)). What happens if Wi-Fi drops mid-walk is undocumented, so assume the robot keeps going.
4. **The local API has no authentication.** Owners report that anyone on the same Wi-Fi can drive the robot ([sirius-android](https://github.com/phichua/sirius-android), [dev kit](https://github.com/PHCsubOceana/sirius-dev-kit)). Hengbot's own v2.3.6 configuration, in the package linked from [Update #13](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4630429), sets authentication to off. Use an isolated network and never forward its ports to the internet.
5. **Do not build on `hengbot-api`.** Its last release was 0.1.4 on 2024-11-28 ([PyPI](https://pypi.org/project/hengbot-api/)), and it connects to port 10710 ([source](https://github.com/Hengbot-Dynamics/hengbot-api/blob/main/hengbot_api/sparky.py)), which an owner found closed on 2.4.3 ([sirius-android](https://github.com/phichua/sirius-android)).

## Identify the firmware, then make read-only checks

**1. Prepare the robot.** Put it on the floor with clear space, not on a table. Hold the back button for 3 seconds to power on. Charge through the **tail** USB-C port with a USB-PD supply of 30 W or more ([FCC manual, 2026-12-04](https://fccid.io/2BZDU-RB01-B/User-Manual/Users-Manual-9873764)). Plugging it into the Mac is not needed for any step below.

**2. Read the version on the face screen.** Look for a System or System Information page and photograph it. An older vendor guide says that page shows system details ([v1.0 UI guide](https://hengbot-dynamics.github.io/heng-docs/docs/tutorial-basics/quick_start_two)). Gestures differ by firmware: swipe left opens the menu from the March 2026 release ([Update #13](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4630429)), while 2.5.2 uses a long press ([changelog notes](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/firmware-changelog-fr.md)). Do not tap **Confirm** after **Check for Updates**.

**3. Connect by one of two routes**, both from Hengbot's [Usage Manual, in the Sirius Data Guide](https://drive.google.com/file/d/1y1ZtOIzrn7zwwgvmv3KaYHqiSp0B1uri/view) (firmware 2.3.2 era):

| Route | Steps | Best for |
|---|---|---|
| Robot hotspot | **Setting** → turn on **Hotspot**; join `sirius_xx` from the Mac; open `http://192.168.233.1:5173`. The default password is in manual §5.3.1. | A first look with no router |
| Your Wi-Fi | Make a Wi-Fi QR code; open **Network** on the face screen; show the code to the camera; read the IP under **Connection**. | Programming |

**4. Run read-only checks.** These requests do not command motion. The paths come from an owner's [API test file](https://github.com/dspeers/sirius-control-panel/blob/main/test_api.py) and [panel source](https://github.com/dspeers/sirius-control-panel/blob/main/sirius-panel.py). I have not run them.

```bash
IP=<robot-ip>
curl --max-time 5 http://$IP:8088/api/v1/system/ping
curl --max-time 5 http://$IP:8088/api/v1/ota/check        # read data.current_version
curl --max-time 5 http://$IP:8088/api/v1/battery/status   # percentage is a 0-1 ratio
curl --max-time 5 http://$IP:8088/api/v1/openapi-map      # routes this firmware offers
```

The `ota/check` call reports the version. It may also make the robot contact Hengbot's update server (inference), but it is not an install command. Save all four outputs.

**5. Ask Hengbot support for a recovery kit that matches your version** before considering any update. The kit is emailed individually, and I found no public copy. Hengbot's manual says failed updates roll back automatically, but the repeated 2.4.8 failures show you should not rely on that.

### What USB can and cannot do

The FCC manual labels the tail port "charging/data" and the two head ports "for debugging/expansion" ([FCC manual](https://fccid.io/2BZDU-RB01-B/User-Manual/Users-Manual-9873764)). CNX Software says one head port is for debugging and the other for peripherals, but not which is which ([CNX, 2025-08-04](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/)). Hengbot also lists a USB-C cable among the requirements for its Blender motion workflow ([Hengbot blog, December 2026](https://hengbot.com/blogs/news/how-to-program-a-robot-dog)).

One owner's spring 2026 repair involved a COM4 serial port that disappeared ([Kickstarter comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)). That suggests some USB serial route exists (inference). The port, baud rate and Mac behaviour remain unknown. If you do plug it in, comparing `ls /dev/cu.*` before and after is a harmless way to see whether a serial device appears. Do not flash anything through it.

## Choose the programming route by firmware version

| Firmware | Start with | Evidence and limits |
|---|---|---|
| Legacy "v1.0"/Sparky | `ws://<IP>:10710/getjson` with `hengbot-api` | Vendor code. Hengbot retired this protocol on 2026-08-18. |
| 2.3.x | Vendor web page on the hotspot | Vendor manual. I found no owner-verified command list. |
| 2.4.3 | WebSocket 8765, **lowercase** names: `play_motion`, `set_robot_mode` | [Owner-tested](https://github.com/phichua/sirius-android). Uppercase names were rejected. |
| 2.4.5 to 2.4.8 | REST on 8088 | [Control panel](https://github.com/dspeers/sirius-control-panel) requires 2.4.5+. WebSocket name case is not established. |
| 2.4.10, 2.4.12 | Read-only REST checks first | No project claims testing on these. |
| 2.5.0 to 2.5.5 beta | REST, plus WebSocket 8765 with mostly **uppercase** names | [Dev kit](https://github.com/PHCsubOceana/sirius-dev-kit), measured on 2.5.0 and 2.5.5. |
| 3.x | Vendor portal first | No project claims testing. |

### The easiest Mac start: one Python file over REST

**[sirius-control-panel](https://github.com/dspeers/sirius-control-panel)** is the best first tool if you have 2.4.5 or newer. It is MIT-licensed, uses only Python's standard library, and offers driving, poses, actions, battery and camera. Its instructions are `python3 sirius-panel.py <IP>`, then open `http://localhost:8777`. Read the source before running it; I did not run it. Its [source](https://github.com/dspeers/sirius-control-panel/blob/main/sirius-panel.py) also shows a working REST walking sequence:

1. `POST /behavior/pause {"paused":true}`
2. `POST /user/robot-mode {"robot_mode":"ground"}`
3. `POST /gait/move/forward {"speed":...}`, repeated every 350 ms
4. `POST /gait/stop {}`

### The traps that make working code look broken

Owners report these behaviours ([API reference](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md), [sirius-android](https://github.com/phichua/sirius-android)):

- After power-on, swipe up once on the face screen. Remote commands do not wake it the first time.
- Pause autonomous behaviour, or it overrides you. Play actions at priority 5.
- Switch from the default `desktop` mode to `ground` before walking.
- Speeds are fractions from -1 to 1, not m/s. About 0.10 marches in place; 0.45 to 0.50 walks.
- A `success: true` reply does not prove movement. The dev kit saw identical `attitude_control` replies whether or not the robot moved ([test notes](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260902_attitude.md)).
- The camera can stay black until vision detection is enabled ([control panel](https://github.com/dspeers/sirius-control-panel)).

### A minimal 2.5.x program (assembled, untested)

I built this from the owner-documented message format. **It has passed only a syntax check, and has never been run against a robot or simulator.** It uses a counted-step command so the request itself is limited, which should be safer than open-ended walking if the link drops (inference). Start with the robot already standing on the floor, and stay within reach.

```python
# pip install websocket-client      Firmware 2.5.x only. UNTESTED.
import json, time, uuid, websocket

IP = "<robot-ip>"
ws = websocket.create_connection(f"ws://{IP}:8765/?audience=web", timeout=6)

def request(name, data=None, wait=6):
    rid = uuid.uuid4().hex[:12]
    ws.send(json.dumps({"type": "request", "request_type": name,
                        "request_id": rid, "data": data or {}}))
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:          # skip pushed events
        msg = json.loads(ws.recv())
        if msg.get("type") == "response" and msg.get("request_id") == rid:
            if not msg.get("success"):
                raise RuntimeError(f"{name}: {msg}")
            return msg
    raise TimeoutError(name)

MOVE = False                                    # leave False for a read-only run
try:
    print(request("BATTERY_GET_STATUS"))
    print(request("USER_GET_ROBOT_MODE"))
    if MOVE:
        try:
            request("BEHAVIOR_SET_PAUSE", {"paused": True})
            request("USER_SET_ROBOT_MODE", {"robot_mode": "ground"})
            request("gait_step_move", {"linear_x": 0.45, "linear_y": 0,
                                       "angular_z": 0, "steps": 2})
            time.sleep(3)
        finally:
            for name, data in (
                ("gait_control", {"linear_x": 0, "linear_y": 0, "angular_z": 0}),
                ("USER_SET_ROBOT_MODE", {"robot_mode": "desktop"}),
            ):
                try:
                    request(name, data)
                except Exception as exc:
                    print("CLEANUP FAILED:", name, exc)
finally:
    ws.close()
```

The script leaves autonomous behaviour paused. Send `BEHAVIOR_SET_PAUSE {"paused": false}` when you want it back, and expect the robot to move by itself afterwards.

### What the current interfaces expose

An owner counted **125 REST routes on 2.5.5**, but the robot's route map leaves the payload schemas empty ([REST check, 2026-09-01](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_api_v1.md)). Everything below is owner-reported unless noted.

| Function | Interface | Status |
|---|---|---|
| Walking, actions | REST 8088; WebSocket 8765 | Reported working |
| Body and head pose | WebSocket `attitude_control` | Works in radians. `body_roll` did nothing on 2.4.3. |
| Camera | WebRTC signalling on 8766; MJPEG on 8080 | See the conflict table |
| IMU | REST `/sensor/imu` | Works; returns a quaternion |
| ToF distance | REST `/sensor/tof` | [No valid data on 2.5.5](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_tof_coupe.md); worked on 2.4.8 and earlier |
| LEDs | UDP 8768 | Reported working |
| Behaviour trees, "skills" | REST `/tree`, `/skill` | Listed, not exercised |
| Motor torque and mode | REST `/motor` | Listed. Avoid at first: Hengbot warns that changing torque settings can [collapse the robot or injure someone](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/python_api.md). |

Do not send REST head or body poses until you know the units. The control panel sends values that look like degrees, while the status route returns values that look like radians.

### SSH and ROS 2 give the deepest access

Hengbot's files specify Ubuntu 22.04 and ROS 2 Humble. Owners report root SSH on port 22, about 30 ROS nodes and 130 topics, and custom Python running onboard ([dev kit](https://github.com/PHCsubOceana/sirius-dev-kit), [tool README](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/tool/README.md)). Once you have a shell, `cat /root/VERSION` should confirm the firmware. The documented environment is:

```bash
source /opt/ros/humble/setup.bash
source /root/sirius_ros2/install/setup.bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
[ -f /root/cyclonedds.xml ] && export CYCLONEDDS_URI=file:///root/cyclonedds.xml
ros2 node list
```

No manual I read gives owners the root password, so ask Hengbot support at support@hengbot.com. One owner reports that every unit ships with the same one ([explorations360](https://explorations360.com/en/sirius)). Add your SSH key first, then change the password, but note that the same author warns vendor update tools expect the original.

### Other tools

- **[sirius-dev-kit / Studio 360](https://github.com/PHCsubOceana/sirius-dev-kit)** (v2.9.4, 2026-12-30) is the most complete project. It includes a simulator, an action compiler and an [MCP server](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/tool/sirius_mcp.py). Its launchers are for Windows, the Python bridge is untested on Mac, and AI control was tested only in the simulator.
- **[sirius-voice-bridge](https://github.com/dspeers/sirius-voice-bridge)** (2026-07-20) runs local voice control on Apple Silicon against 2.4.8. It depends on a companion repository that is not public.
- **[sirius-android](https://github.com/phichua/sirius-android)** (2026-09-02) targets 2.4.3 only.
- **Blender motion editing** needs Windows or Linux and Blender 4.3.2, according to Hengbot. macOS is not listed ([Hengbot blog](https://hengbot.com/blogs/news/how-to-program-a-robot-dog)).
- **Hengbot's own GitHub** has five public repositories, none of them a current SDK ([organization](https://github.com/Hengbot-Dynamics)). I found no URDF or MJCF robot model. Hengbot's December 2026 blog says its simulator is not open yet.

## Where the sources disagree

| Question | Conflict | Stronger source |
|---|---|---|
| Does MJPEG work on 8080? | The control panel uses `:8080/video_stream`; the dev kit marks it "to be confirmed". | The control panel, for 2.4.5 to 2.4.8, because its author drove a real robot. On 2.5.x prefer WebRTC on 8766. |
| Is 8765 a web page? | Hengbot's 2.3.2-era manual says it is a landing page; an owner on newer firmware says it is [WebSocket only](https://explorations360.com/en/sirius). | Each for its own era. Trust the owner on 2.5.x. |
| Which USB-C ports carry data? | The FCC manual says the tail is "charging/data"; CNX and the manual describe the head ports as debug/expansion. | The FCC manual for labels. No source shows what a Mac sees. |
| When did REST arrive? | Hengbot's v2.3.6 files ([Update #13](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4630429)) already configure 8088; the control panel says 2.4.5+. | The control panel for usable routes. An open port alone does not identify the version. |
| What is the newest firmware? | One owner lists [2.4.8 stable and 2.5.5 beta](https://explorations360.com/en/sirius), rechecked 2026-12-30. Backers mention 2.4.12, and one mentions "3.1". | Unresolved. Hengbot [targeted 3.0.x for November 5-12](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4836085); December backers say it had not arrived. |
| Which ROS domain ID? | The dev kit sets [33](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/tool/README_suivi_cible.md); the voice bridge reports [37](https://github.com/dspeers/sirius-voice-bridge/blob/main/RUNBOOK.md). | Neither. Read it on your robot. |
| Is programming limited to EDU? | The Japanese sales page says [buy EDU for developer mode](https://www.makuake.com/project/siriusjp/), and one owner agrees. Community tools mention no edition check. | Unresolved. Basic local control probably works on any edition (inference). |

## The hardware is capable, but published specs mix generations

Sirius is a roughly 1 kg quadruped with 14 joints: three per leg and two in the head. Its main computer is a D-Robotics RDK X3 rated at up to 5 TOPS, according to the [chip supplier](https://en.d-robotics.cc/blog/hengbot-launches-sirius-on-kickstarter-a-programmable-robotic-dog-with-d-robotics-rdk-x3-as-its-brain-for-consumers). A separate ESP32 runs the joints, according to an [owner's investigation](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_tof_coupe.md). [CNX](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/) lists an 8 MP camera, stereo microphones, a speaker, a 1.8-inch LCD, a ToF sensor, a 6-axis IMU, Wi-Fi and Bluetooth 4.2.

| Spec | Older vendor manual | 2025-2026 material |
|---|---|---|
| Compute | [Cortex-A7, 64 MB](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/i18n/zh-Hans/docusaurus-plugin-content-docs/current/intro.md) | [Quad Cortex-A53, 1.2-1.5 GHz](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/) |
| Speed | [0.4 m/s](https://hengbot-dynamics.github.io/heng-docs/docs/intro); its Python page says [0.28 m/s](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/python_api.md) | [About 0.5 m/s](https://www.makuake.com/project/siriusjp/) |
| Joint torque | [0.6 N·m max](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/i18n/zh-Hans/docusaurus-plugin-content-docs/current/intro.md) | [Up to about 0.8 N·m](https://www.makuake.com/project/siriusjp/) |
| Battery | [2,200 mAh](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/i18n/zh-Hans/docusaurus-plugin-content-docs/current/intro.md) | [2,250 mAh](https://www.prnewswire.com/news-releases/hengbot-launches-sirius-an-ai-based-programmable-and-customizable-robotic-dog-for-consumers-302487927.html) |
| Active runtime | [45-50 min](https://hengbot-dynamics.github.io/heng-docs/docs/intro) | [40-60 min](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/) |
| Maximum load | [300 g](https://hengbot-dynamics.github.io/heng-docs/docs/intro) | None found |

The newer column is the better guide to a shipped Sirius, because the older manual still contains text from the earlier Sparky robot. The figures are still vendor or press numbers; I found no independent measurements. RAM and storage are unknown.

Plan for falls and heat. [Gizmodo (July 2025)](https://gizmodo.com/this-robot-dog-is-as-good-at-walking-as-i-am-at-being-a-robot-dog-2000623865) found that its demo unit fell often and could not right itself. [TechRadar (2025-12-04)](https://www.techradar.com/computing/i-went-hands-on-with-hengbot-sirius-an-ai-robot-that-left-me-wanting-more) also saw a "shockingly high" number of falls. Hengbot's [older manual](https://hengbot-dynamics.github.io/heng-docs/docs/intro) says hot motors shut off until they cool. One developer reports that there is [no true motor-temperature or current sensor](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/PUBLICATION_REST_AND_HEAT_EN.md), which contradicts the temperature feedback [advertised in Japan](https://www.makuake.com/project/siriusjp/). Keep early sessions short.

Voice is the main privacy concern. On 2.4.8, an owner found that stock speech recognition [streamed audio to ByteDance's cloud](https://github.com/dspeers/sirius-voice-bridge/blob/main/PROTOCOL.md). Local movement control does not need the cloud.

## The useful community is on GitHub

| Venue | State on 2026-12-31 |
|---|---|
| [Kickstarter comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments) | The only busy public venue: 1,491 comments, mostly complaints. Only backers can post. |
| [explorations360](https://explorations360.com/en/sirius) and its [dev kit](https://github.com/PHCsubOceana/sirius-dev-kit) | Best technical source, updated 2026-12-30. The full API reference is in French. |
| [Facebook group](https://www.facebook.com/groups/1861595994206289) (official) | About 3,400 members and no posts in the last month. |
| Discord (official) | One backer called it "absolutely dead" in December. I found no working public invite. |
| [Backers' forum](https://sirius-backers.freeforums.net/) (unofficial) | Did not load; current state unknown. |
| [Robots Around The House](https://robotsaroundthehouse.com/threads/hengbot-sirius-dog.1201/) | Two posts from July 2025, both by people who did not buy. |

A GitHub issue on one of the project repositories is probably the best way to reach someone technical (inference). I found no real programming tutorial on video. The closest is a [38-minute setup walkthrough](https://www.youtube.com/watch?v=I6YXMquWl2I) from March 2026. Another owner shows [autonomous exploration built with Claude's help](https://www.youtube.com/watch?v=ZAI8gNxwfpY), without a code link.

Owners praise the build and movement, and criticise the software, support and missing app. That sample leans negative, because people with working robots post less.

## Hengbot is active, but its support is uneven

Hengbot is a small company [registered in Chongqing in 2022](https://insidechinaai.com/hengbot/). It raised **$912,768 from 1,150 Kickstarter backers** ([campaign](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)). One outlet reported [new funding in July 2026](https://www.hzai.com/found/article/view/648). An [FCC grant](https://fccid.io/2BZDURB01B) dated 2026-12-04 and December blog posts show recent activity. The US store was [waitlist-only](https://hengbot.com/pages/hengbot-sirius-ai-dog-robot) on 2026-12-31.

Delivery on software is weaker. In October 2026 Hengbot apologised for AI performance, firmware stability, the late app and poor communication ([Kickstarter comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)). My searches found no Hengbot app in the US App Store or Google Play. Backers reported the vendor web console offline from about mid-November, and an owner found the update server unresponsive on 2026-12-30 ([explorations360](https://explorations360.com/en/sirius)). A backer also reported that the console sends credentials unencrypted; Hengbot later claimed a fix. Avoid entering Wi-Fi or API credentials there.

The direct-store warranty runs one year from first activation. It can exclude damage from control software that exceeds published limits ([return policy](https://hengbot.com/pages/return-refund-policy)).

### Recheck the vendor portal after January 2

Hengbot's current documentation portal, [user.hengbot.com](https://user.hengbot.com/en/heng-docs/intro), returned a maintenance page on 2026-12-31. The page said service was expected to resume on January 2. When it returns, check these items first, because they should supersede the community findings:

- **Sirius Core API** (an owner saw version 4.0.0): payloads, pose units, command names by firmware, and what happens to walking when the connection drops.
- **Firmware and recovery:** the newest version, release notes, any 2.4.8 fix for affected hardware batches, and downgrade or factory-reset steps.
- **[Action editing](https://user.hengbot.com/en/heng-docs/user-manual/action-editing):** project files, USB port and any macOS support.
- **[Temperature limits](https://user.hengbot.com/en/heng-docs/user-manual/sirius-usage-temperature)** and **[joint replacement](https://user.hengbot.com/en/heng-docs/user-manual/joint-replacement).**
- **Third-party AI keys:** the guide listed for 2.4.8.
- **Editions and 3.x:** whether developer access depends on EDU, and any 3.x API documentation.

### What was not checked

- **Your robot:** the desk research made no connection. Later checks are listed under "Verified on your robot". SSH login was not tried, and its edition and hardware batch are unknown.
- **Reddit:** blocked to the research tools, so this is not evidence that no community exists there.
- **The backers' forum, Discord and Facebook posts:** not readable.
- **Kickstarter:** about 400 comment threads were loaded and keyword-filtered. Collapsed replies were not opened.
- **Videos:** judged from titles, descriptions and chapters, not watched in full.
- **Chinese sources:** Gitee was blocked, and Bilibili was not searched under the product's Chinese name, 哮天.
- **Archived vendor docs:** the Wayback Machine refused requests.
- **Third-party code:** read but never run.
- **Not found:** a factory-reset procedure, a full reflash image, a USB console guide, a hardware revision list, or a formal security audit.

## Conclusion

The firmware version decides almost everything: which commands work, which tools apply, and how risky an update is. A robot that works today on an older version is worth more than one on the newest version without a repair kit. Treat the current firmware as something to preserve, not a problem to fix.

If the robot reports 2.4.5 to 2.4.8, start with the control panel. If it reports 2.5.x, use the dev kit's documentation with your own small Mac client. If it reports anything else, stop after the read-only checks and compare the result with the vendor portal once it returns.

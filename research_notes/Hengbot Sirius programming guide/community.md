# Hengbot Sirius owner and developer community

Checked 2026-12-31. Kickstarter shows only relative dates ("6 months ago") on comments, so those are given here as approximate months. Kickstarter comments have no usable permalinks; "KS comments" always means the campaign comments page. Backers are not named. No third-party code was run; "looks functional" is judged from reading code, commits and authors' own test notes.

## Which forums and channels exist?

### Takeaway
The community is tiny and scattered. The Kickstarter comments page is the only busy public venue, and it is mostly complaints. Useful programming knowledge sits in three or four GitHub repos and one French website, not in a forum.

### Cited Findings
- **Kickstarter comments (official campaign page): most active.** 1,491 comments, 16 updates, 1,150 backers, $912,768 pledged; only backers can post, anyone can read. Newest comment seen was 6 days old; the campaign page was last updated October 22, 2026 — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- **Discord (official): exists, reported dead.** Hengbot posted an invite "valid for 7 days" on January 30, 2026 — [KS update #10](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/posts/4598231). In mid-December 2026 one backer called it "absolutely dead" and another found nothing useful there; around July 2026 an owner said they had posted videos on it — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments). Hengbot says the invite for EDU backers' "Private Engineering Group" is sent by email (vendor claim, ~July 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- **Facebook group "Hengbot Sirius Official Launch Group" (official): large but silent.** Private, 3.4K members (3,403), created March 13, 2023, "No posts in the last month", no new members in the last week; posts are members-only — [Facebook group](https://www.facebook.com/groups/1861595994206289), linked from [hengbot.com](https://hengbot.com/)
- **Backers' forum (unofficial):** a disappointed backer set up sirius-backers.freeforums.net and advertised it repeatedly around June-July 2026 — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments). It did not load here (see Gaps).
- **YouTube (official):** @Hengbot_Universe, 292 subscribers, 27 videos, all promotional clips; every upload listed is marked "1y ago" — [channel](https://www.youtube.com/@Hengbot_Universe/videos)
- **X (official):** @Hengbot_Sirius; the only post visible was from September 10, 2025 — [X](https://x.com/Hengbot_Sirius)
- **Robots Around The House forum (unofficial, general companion robots):** the Sirius thread shows two posts from July 2025, both by people who decided *not* to buy, citing falls, no self-charging and Kickstarter risk. It loaded without login. It contains **nothing** about firmware, bricking, recovery or edition differences — [thread](https://robotsaroundthehouse.com/threads/hengbot-sirius-dog.1201/)
- **GitHub issues:** only three issues exist across the four main community repos, all on sirius-voice-bridge — [issues](https://github.com/dspeers/sirius-voice-bridge/issues?q=is%3Aissue)
- **Vendor GitHub:** Hengbot-Dynamics has 5 public repos; heng-docs was last pushed November 5, 2026, hengbot-api November 28, 2024 — [Hengbot-Dynamics](https://github.com/Hengbot-Dynamics)

### Inferences
- With an official group of 3.4K members silent for a month and Discord described as dead, posting a GitHub issue to the project authors is probably the most productive way to reach someone technical.

### Gaps
- **Reddit: not checked.** Search tools and the browser both refuse reddit.com. "No Reddit community" must not be concluded from this.
- **sirius-backers.freeforums.net:** plain fetch returned nothing/HTTP 406 and Chrome never finished loading it. Size, activity and whether it still exists are unknown.
- **Discord:** member count unknown; the January invite no longer resolves, and no current public invite was found.
- **Bilibili:** a logged-out search for "hengbot" returned only unrelated videos. The product's Chinese name appears to be 哮天 (Xiaotian), used in the [vendor API README](https://github.com/Hengbot-Dynamics/hengbot-api); the company name 恒之未来 comes from an [ITHome article](https://www.ithome.com/0/835/624.htm) seen only as a search summary. Web searches with those names found no Chinese owner community. Bilibili was not searched under 哮天.
- **Hacker News:** the Algolia search returned only fuzzy, unrelated matches for "hengbot".

## Which third-party projects exist?

### Takeaway
Four real community code projects by three authors, all from July-December 2026. **sirius-dev-kit** is the most complete and the only one maintained this month, and it includes an MCP server. The projects target different firmware generations and do not share one protocol, so check the robot's firmware version first.

### Cited Findings

**Summary table** (stars, dates from the GitHub API on 2026-12-31)

| Project | What | Firmware | Last commit | Stars | Looks functional? |
|---|---|---|---|---|---|
| [PHCsubOceana/sirius-dev-kit](https://github.com/PHCsubOceana/sirius-dev-kit) | Docs, browser control app, simulator, action-file compiler, MCP server | 2.5.5 beta (earlier work on 2.5.0) | 2026-12-30 (v2.9.4) | 2 | Yes; extensive on-robot test notes, but some parts only simulator-tested |
| [dspeers/sirius-control-panel](https://github.com/dspeers/sirius-control-panel) | Single-file Python web panel over REST | 2.4.5+ | 2026-07-19 | 4 | Likely yes; author drove a real robot with it, plus a small API test suite |
| [dspeers/sirius-voice-bridge](https://github.com/dspeers/sirius-voice-bridge) | Local wake word + Whisper + Qwen voice control | 2.4.8 | 2026-07-20 | 2 | Partly; direct mode reported working, see broken dependency below |
| [phichua/sirius-android](https://github.com/phichua/sirius-android) | Android app over WebSocket | 2.4.3 only | 2026-09-02 | 0 | Yes on 2.4.3 per author |
| [mitchrk/sirius-osrd](https://github.com/mitchrk/sirius-osrd) | "Open Source Firmware" | n/a | 2026-06-29 | 0 | **No: empty repository** |

**sirius-dev-kit (explorations360, French; Apache-2.0)**
- A Python/FastAPI bridge plus React UI: joysticks, WebRTC camera, 14-motor telemetry and a cut-out on sustained motor load. Launchers are Windows `.bat`; the bridge is described as platform-independent but untested elsewhere — [README](https://github.com/PHCsubOceana/sirius-dev-kit)
- Includes a **simulated robot** that speaks the real protocol, so code can be tried without hardware — [README](https://github.com/PHCsubOceana/sirius-dev-kit)
- Includes **`tool/sirius_mcp.py`, a stdio MCP server** for Claude Desktop or any MCP client, added in v2.9.4 on 2026-12-30. It talks to the running Studio 360 bridge, not directly to the robot. Tools cover state, listing/playing actions, stepping, posture, body orientation, LEDs, face animations, one camera photo and stop; movement is refused until allowed in the UI — [source](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/tool/sirius_mcp.py). The author says AI control has been tested **only on the simulator** — [explorations360.com/sirius](https://explorations360.com/sirius)
- Documents 59 WebSocket commands and a ROS 2 inventory of 29 nodes and ~130 topics — [README](https://github.com/PHCsubOceana/sirius-dev-kit)
- Reports 125 REST routes on 2.5.5, including user-editable behaviour trees, deployable "skills" and action-file upload/download, more than the vendor publishes — [REST check, 2026-09-01](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_api_v1.md)
- Decoded the action files (AVI containers with JSON frames at 100 fps); says the robot's player reads its hand-made files directly — [README](https://github.com/PHCsubOceana/sirius-dev-kit)
- Low adoption: the v2.9.2 zip (September 2026) has 11 downloads — [releases](https://github.com/PHCsubOceana/sirius-dev-kit/releases)

**dspeers projects**
- Control panel: Python standard library only, MIT licence. It proxies REST on port 8088 and MJPEG video on 8080, and offers driving, pose, 200+ actions, battery and motor temperature. It states firmware older than 2.4.5 is not supported — [README](https://github.com/dspeers/sirius-control-panel)
- Voice bridge: "Hey Jarvis" wake word → Whisper → REST action, falling back to a local Qwen model through Ollama; macOS on Apple Silicon. An older mode impersonates the ByteDance/Volcano speech endpoint the robot calls, which needs root SSH — [README](https://github.com/dspeers/sirius-voice-bridge). The [runbook](https://github.com/dspeers/sirius-voice-bridge/blob/main/RUNBOOK.md) records end-to-end success on 2026-07-16.
- Its README depends on a `sirius-llm` repo that is not public, reported July 23, 2026 and still open — [issue #1](https://github.com/dspeers/sirius-voice-bridge/issues/1)

**phichua/sirius-android**
- Standalone APK with drive pads, 180 actions, posture, camera and telemetry. The author found that 2.4.3 uses `ws://<ip>:8765` with **lowercase** command names, that the documented port 10710 is closed, and that the uppercase names in the dev kit are rejected — [README](https://github.com/phichua/sirius-android)
- Announced on Kickstarter around late August/early September 2026; Hengbot answered politely but advised caution with third-party APKs — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments). The two most-downloaded builds have 26 and 23 downloads — [releases](https://github.com/phichua/sirius-android/releases)

**Unpublished or minor**
- An owner built autonomous exploration, face recognition and voice control "with the help of Claude", offloading to a PC with Whisper and using cloud Haiku for object identification. Video August 14, 2026; no code link in the description — [YouTube](https://www.youtube.com/watch?v=ZAI8gNxwfpY)
- A backer said around late November 2026 that they are building a control app and considering a mobile keyframe animation designer — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- 3D prints: one result, "Sirus AI dog Shoes v1" — [Printables](https://www.printables.com/model/1666250-sirus-ai-dog-shoes-v1). MakerWorld and Thingiverse searches for "hengbot" returned only unrelated items.

**False friend**
- Vendor package `hengbot-api` (0.1.4, November 28, 2024) was written for the earlier Sparky robot — [repo](https://github.com/Hengbot-Dynamics/hengbot-api); the dev-kit author calls it a false friend — [explorations360.com/sirius](https://explorations360.com/sirius). Hengbot retired its Sirius v1.0 WebSocket chapter on August 18, 2026 — [heng-docs commits](https://github.com/Hengbot-Dynamics/heng-docs/commits/main)

### Inferences
- Protocol by firmware, combining the projects: 2.4.3 = lowercase WebSocket commands on 8765; 2.4.5+ = REST on 8088; 2.5.x = mostly uppercase WebSocket commands plus REST. The dev-kit author suspects the change came with 2.4.5 ("API protocol updated", June 2026) — [changelog summary](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/firmware-changelog-fr.md)
- For Mac users, the control panel is the lowest-effort start: one file, no dependencies.

### Gaps
- No Home Assistant integration, standalone ROS bridge package, or second MCP server was found (GitHub repo/code search and web search). The robot runs ROS 2 internally.
- No project claims to be tested on 2.4.12 or 3.x.

## What do owners report about programming it?

### Takeaway
Local control works well once the version-specific traps are known. The weak points are firmware updates, the vendor's web console, voice/AI, and undelivered EDU material. **Do not install 2.4.8 over the air without a recovery route ready.**

### Cited Findings

**Works (owner reports)**
- Movement over local REST, with an own LLM and speech recognition on a Mac, "works pretty fast"; robot movement called "pretty amazing", the microphone "pretty bad" (~July 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- The robot runs Linux and accepts root SSH. The same owner says the password is in the kit Hengbot shared via Google Drive (~July 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments). The dev-kit author locates it in the vendor's OTA script `manual_ota_deploy.py` — [SECURITE.md](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/SECURITE.md)

**Traps and workarounds** — all from the [dev kit README](https://github.com/PHCsubOceana/sirius-dev-kit) unless noted
- Robot marches in place: speeds are -1 to 1 fractions, not m/s.
- It ships in `desktop` mode, which restricts gait; switch to `ground`.
- Actions at default priority lose to autonomous behaviour; use priority 5.
- ROS nodes invisible: set `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`.
- The first three were independently reported by the [Android author](https://github.com/phichua/sirius-android).
- Camera black: video frames only flow once vision detection is enabled — [control panel README](https://github.com/dspeers/sirius-control-panel)

**Vendor web console (http://8.163.38.44:8082)**
- Browsers block the remote page from reaching a local IP. One owner copied the page and served it locally, which worked (~July 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- Hengbot's own workaround is a Chrome flag treating that insecure origin as secure (~July 2026); the affected owner said it still failed — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- From about mid-November 2026 several backers reported the console offline and update checks ending in "Request timed out"; one still on 2.4.5 reported the timeout again in mid-December — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)

**Firmware failures**
- **Original source of the 2.4.8 bricking quote:** a Kickstarter superbacker, ~July 2026: "The 2.4.8 update essentially bricked my robot." They later said the power button no longer worked and the battery had to be disconnected — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- It was not isolated. A second owner's robot froze after updating (~July 2026). Both recovered to **2.3.6** with a PC repair kit emailed by Hengbot, updated to 2.4.8 from the robot's screen, and bricked it **again** (~August 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- Hengbot confirmed reproducing the fault, blaming incompatibility between the new firmware and certain hardware batches (~August 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- One owner succeeded by rolling back, installing 2.4.5, then 2.4.8 with auto-reboot turned **off** (~July 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- Hengbot's advice for a bad 2.4.8 update was to flash 2.4.5 from the console's System Update page (~July 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- A different brick in March-April 2026 involved a missing recovery .bin and a vanished COM4 serial port; the owner reported it fixed after vendor help — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- 2.4.12 (~September 2026): one owner reported continuous rebooting; another reported falling and jerking that cleared after two restarts — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- 2.5.5 beta disables the ToF distance sensor at every boot; verified by one developer on one robot, September 1, 2026 — [ToF report](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_tof_coupe.md)
- 3.0.x was promised for November 5-12, 2026 with updated API docs, reinforcement-learning material and AI agent project files (vendor claim). Backers in December say it has not arrived. One self-described tester on "3.1" praised it (~early December) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)

**Voice and AI**
- Neither the LLM nor speech recognition is configured by default. Speech goes to a China-based cloud service needing its own account, and was "EXTREMELY SLOW" (~July 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments). A US owner said on October 6, 2026 that the recommended speech provider is unavailable in the US — [issue #3](https://github.com/dspeers/sirius-voice-bridge/issues/3)
- Hengbot confirmed that continued AI use is pay-per-use through DeepSeek after 30-45 free days (October 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)

**Developer access by edition**
- The $959 "Hidden Gem" EDU tier listed Creator Studio Pro, a Developer Access License, R&D Hardware Protection, expert support and a private developer group — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- Per one EDU backer's published account (October-November 2026), Hengbot said Creator Studio Basic/Pro are not separate software but built-in features, and that the developer licence is mainly API documentation — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- Hengbot says it bulk-emailed EDU materials on May 2, 2026; several EDU backers said they never got them (~June-July 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- One owner says customisation is only possible on the EDU/dev version (~June 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)

**Security**
- The robot has no authentication; anyone on the Wi-Fi can drive it — [Android README](https://github.com/phichua/sirius-android), [dev kit README](https://github.com/PHCsubOceana/sirius-dev-kit)
- A backer reported the web console sends Wi-Fi and API credentials unencrypted (~July 2026); by an August 24 email Hengbot claimed fixes at a new address (vendor claim, quoted by the backer) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- The dev-kit author believes the root password is probably identical on all units — [SECURITE.md](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/SECURITE.md). A commenter publicly posted what they say is that password on November 14, 2026 — [issue #3](https://github.com/dspeers/sirius-voice-bridge/issues/3). It is not reproduced here and was not tested.

### Inferences
- None of the community tools' READMEs mention an edition check, so basic local control probably works on any edition. This is untested.
- Keep the robot on a trusted or isolated network. Changing the root password is sensible, but the dev-kit author warns the vendor's OTA tool expects the original.
- If the robot currently works, record its version and get the repair kit before updating.

### Gaps
- No source compares developer access on PRO, EDU, Starter and Essentials directly.
- The repair kit and guide are emailed individually; no public copy was found.
- Whether the vendor console and update server work today was not tested.
- About 400 of the comment threads were loaded and keyword-filtered, not all read; collapsed replies were not opened.

## What are the common complaints and praise?

### Takeaway
Owners consistently praise the hardware and movement, and consistently criticise software, support and missing features. This is a self-selected, angry sample: people whose robot works post less.

### Cited Findings

**Praise (owners)**
- "Truly exceptional" manufacturing that "only lacks suitable software" (~late November 2026); another called it really well made (~June 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- One owner was happy on day one with the gamepad: walking, barking, dancing (~July 2026) — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)
- A March 13, 2026 review found build quality "incredibly solid" but the software poor: fine for tinkerers, "garbage" for average users — [YouTube](https://www.youtube.com/watch?v=KQLkrEQkjz4)

**Complaints (owners)** — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments) for each
- **App:** no working official app; dates slipped from July to September, October, then November 2026.
- **Features:** little or no autonomy, following or voice; "an expensive RC toy" is the recurring description.
- **Support:** unanswered emails, often for months.
- **Shipping (April-July 2026):** invalid or wrong-country tracking numbers, one empty box, one parcel damaged in transit.
- **Contents:** missing gamepads on Pro orders.
- **Hardware:** one rear-right motor stiff and slow after about 15 minutes of use (~August 2026); one EDU backer reports damage after an update made the robot rear up and crash backwards; one reports head covers coming loose at 25-28 °C and an over-tightened, cracked cover (~June 2026).
- **Trust:** refund demands, talk of a class action, and a formal complaint to Kickstarter dated November 28, 2026. At least one builder disagrees that it is a scam and blames over-ambition.

**Heat and measurement (developer)**
- The robot stays warm even lying down because servos remain powered. There is no real motor-temperature or current sensor, and "motor load" is a PWM setpoint — [Rest and heat](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/PUBLICATION_REST_AND_HEAT_EN.md)

**Vendor position**
- In October 2026 Hengbot publicly apologised for AI performance, firmware stability, the late app and poor communication, and promised a longer warranty — [KS comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments)

### Inferences
- Only one individual servo failure was found, so there is no evidence of a widespread servo defect. Bricking by firmware is the better-documented risk.

### Gaps
- No systematic owner data on battery life or long-term durability.
- Launch and trade-show press (Gizmodo, TechRadar, CNX Software) is not owner reporting and was not used here. A [mia-cat.com review](https://mia-cat.com/en/pet-robot/hengbot-sirius-review/) repeats the Kickstarter comments and belongs to the seller of a competing robot.

## Which tutorials or videos show programming?

### Takeaway
No video found is a real programming tutorial. Written material on GitHub and explorations360.com is far better.

### Cited Findings
- **Setup, not coding:** "Initial Setup Guide and Problems I Encountered", 38:46, March 14, 2026. Covers outdated documentation, Wi-Fi QR pairing, an OTA update from 2.3.7 to 2.3.8, and the gamepad — [YouTube](https://www.youtube.com/watch?v=I6YXMquWl2I)
- **Result, not method:** the Claude-assisted autonomy clip, August 14, 2026 — [YouTube](https://www.youtube.com/watch?v=ZAI8gNxwfpY)
- **Trade-show demo:** autonomous mode, camera vision and joystick teleoperation, 10:52, about 11 months old — [YouTube](https://www.youtube.com/watch?v=Otv5Rr7fHuM)
- **Vendor promo:** "How to Train Sirius Like a Pro" is a 10-second clip — [YouTube](https://www.youtube.com/watch?v=W7JFpOBibKY)
- **Best written guides:** [dev kit README](https://github.com/PHCsubOceana/sirius-dev-kit) (English), its [full API reference](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md) (French), [explorations360.com/sirius](https://explorations360.com/sirius) (French, updated December 30, 2026), and the [voice bridge runbook](https://github.com/dspeers/sirius-voice-bridge/blob/main/RUNBOOK.md)
- **Vendor docs need care:** the quick-start guide is now marked as a historical snapshot written for app version 240726 — [heng-docs source](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/quick_start_guide.md)

### Inferences
- Someone starting now should learn from the repos, using the dev kit's simulator first.

### Gaps
- Videos were judged from titles, descriptions and chapter lists; none was watched in full.
- Bilibili content under the Chinese product name was not checked.

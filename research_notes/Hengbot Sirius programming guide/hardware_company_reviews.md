# Hengbot Sirius: hardware, features, company and independent reviews

Research date: 2026-12-31. Labels: **[V]** vendor claim (Hengbot, its supplier or its distributor); **[I]** independent hands-on; **[S]** secondary reporting. No independent bench measurements of speed, torque, payload or runtime were found.

**Read first**
- There are two documentation generations. The pages at hengbot-dynamics.github.io/heng-docs describe the "v1.0" generation and still contain text and specs from the earlier "Sparky" (哮天) robot. Hengbot retired the v1.0 WebSocket protocol in that repo on 2026-08-18. The current docs are at user.hengbot.com.
- user.hengbot.com returned HTTP 503 on 2026-12-31, with a notice that service should resume on 2 January — [Hengbot docs portal](https://user.hengbot.com/en/heng-docs/intro). The current manual could not be read for these notes.

## Full specs (with conflicts shown)

### Takeaway
Sirius is a ~1 kg, 14-DoF indoor quadruped with a 5 TOPS D-Robotics RDK X3-class head, a removable ~2,200-2,250 mAh battery, and roughly 40-60 minutes of active use. Published figures for size, speed, torque and compute differ by source, probably because older documents describe earlier hardware.

### Cited Findings

| Item | v1.0-era manual (GitHub docs) [V] | 2025-2026 material |
|---|---|---|
| Size | [250 x 130 x 250 mm](https://hengbot-dynamics.github.io/heng-docs/docs/intro) | [270 x 150 x 250 mm, 290 mm with tail](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/) (CNX, 2025-08-04) |
| Weight | [960 g](https://hengbot-dynamics.github.io/heng-docs/docs/intro), [incl. 105 g battery](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/i18n/zh-Hans/docusaurus-plugin-content-docs/current/intro.md) | [About 1 kg](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/) |
| Max load | [300 g](https://hengbot-dynamics.github.io/heng-docs/docs/intro) | No newer figure found |
| Speed | [0.4 m/s](https://hengbot-dynamics.github.io/heng-docs/docs/intro); the v1.0 Python page says [0.28 m/s max and 2 rad/s turn](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/python_api.md) | [About 0.5 m/s, faster in developer mode](https://www.makuake.com/project/siriusjp/) (Makuake, Aug 2026) [V] |
| Actuators | [Micro servos, max 0.6 N·m, 120 rpm, 6-8.4 V (7.4 V nominal), 3 A max, TTL bus, 12-bit encoder](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/i18n/zh-Hans/docusaurus-plugin-content-docs/current/intro.md) (Chinese page only) | [Up to about 0.8 N·m and 150 rpm per DoF; angle, angular-velocity, load and temperature feedback](https://www.makuake.com/project/siriusjp/) [V] |
| Compute | [Cortex-A7 1 GHz, 64 MB DDR2, optional 16 MB flash](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/i18n/zh-Hans/docusaurus-plugin-content-docs/current/intro.md) (Chinese page; hidden in an HTML comment in the English source) | [D-Robotics RDK X3, up to 5 TOPS](https://en.d-robotics.cc/blog/hengbot-launches-sirius-on-kickstarter-a-programmable-robotic-dog-with-d-robotics-rdk-x3-as-its-brain-for-consumers) (chip supplier) [V]; [quad Cortex-A53 at 1.2-1.5 GHz](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/) |
| Battery | [2,200 mAh, 7.4 V Li-ion, 8.4 V charge limit](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/i18n/zh-Hans/docusaurus-plugin-content-docs/current/intro.md) | [2,250 mAh](https://www.prnewswire.com/news-releases/hengbot-launches-sirius-an-ai-based-programmable-and-customizable-robotic-dog-for-consumers-302487927.html) |
| Active runtime | [45-50 min](https://hengbot-dynamics.github.io/heng-docs/docs/intro) | [40-60 min](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/); TechRadar reports [45 min](https://www.techradar.com/computing/i-went-hands-on-with-hengbot-sirius-an-ai-robot-that-left-me-wanting-more) |
| Standby | [100-120 min](https://hengbot-dynamics.github.io/heng-docs/docs/intro) | [One to two hours standing still](https://www.cnet.com/tech/mobile/this-1299-robot-dog-plays-soccer-dances-and-can-evolve-with-ai/) (CNET, 2025-06-26) |
| Charging | [PD 30 W, about 50 min when off](https://hengbot-dynamics.github.io/heng-docs/docs/intro) | [50-60 min](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/) |

Other hardware:
- 14 DoF: 3 per leg, 2 in the head — [CNX Software](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/). Each "Neurocore" leg unit combines three actuators — [Makuake](https://www.makuake.com/project/siriusjp/) [V].
- 1.8-inch LCD; 8 MP camera (video to 1080p); stereo mics; 8 Ω 2 W speaker; dot-matrix ToF; 6-axis IMU; magnetic encoders and temperature sensors; RGB strip plus two ear LEDs — [CNX Software](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/).
- 2.4/5 GHz Wi-Fi and Bluetooth 4.2. Two USB-C ports on the back of the head: one for debugging, one for peripherals — [CNX Software](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/). Charging uses a separate USB-C port at the base of the tail — [Mia, citing MonoMax](https://mia-cat.com/en/pet-robot/hengbot-sirius-review/) [S].
- The only touch sensor is on the head/screen — [TechRadar, 2025-12-04](https://www.techradar.com/computing/i-went-hands-on-with-hengbot-sirius-an-ai-robot-that-left-me-wanting-more) [I]. Physical controls: ear buttons select, a tap on the head confirms, a 3-second hold on the back button powers on — [v1.0 manual](https://hengbot-dynamics.github.io/heng-docs/docs/intro).
- Battery is removable — [Makuake](https://www.makuake.com/project/siriusjp/).
- Operating temperature 10-30 °C — [v1.0 manual](https://hengbot-dynamics.github.io/heng-docs/docs/intro). Not waterproof — [Makuake FAQ](https://www.makuake.com/project/siriusjp/).

### Inferences
- The Cortex-A7/64 MB figures are hard to square with an RDK X3 head. They most likely describe Sparky or an early prototype; do not plan software around them. The 0.6 N·m/120 rpm motor figures sit in the same table and may also be old.
- "Up to 0.8 N·m" reads as a peak value. No continuous torque rating was found.

### Gaps
- RAM and storage of shipping units: CNX listed them as "TBD"; nothing later found.
- No independent measurements of any spec.

## Models, editions, revisions and accessories

### Takeaway
Edition names have changed: Kickstarter and Japan used base/PRO/EDU; the late-2026 US store uses Starter/Essentials. EDU was the edition sold with developer access. Current US pages do not mention EDU.

### Cited Findings
- **Sparky (哮天)**: predecessor, 850 g, 14 DoF, first shown August 2024 — [ITHome, 2025-03-05](https://www.ithome.com/0/835/624.htm).
- **Kickstarter PRO** ($859 super early bird): Creator Studio Basic, app, extra battery, Bluetooth joystick. **Kickstarter EDU** ($1,059): adds Creator Studio Pro, a developer access licence, one-time R&D hardware protection, expert support and a private developer group — [CNX Software, 2025-08-04](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/).
- **Japan (Makuake, 28 Aug to 30 Oct 2026)**: base set; PRO adds spare battery and controller; EDU adds one free parts replacement. The page says to buy EDU to use developer mode — [Makuake](https://www.makuake.com/project/siriusjp/).
- **US store (Dec 2026)**: Starter $899 (robot, carry bag, charger, USB-C cable, manual); Essentials $1,059 (adds gamepad, charging dock, extra battery). Same robot in both — [Hengbot blog, 2026-12-13](https://hengbot.com/blogs/news/how-much-is-a-robot-dog).
- Orders were not open on 2026-12-31; waitlist only — [Hengbot product page](https://hengbot.com/pages/hengbot-sirius-ai-dog-robot).
- Earlier price: from $1,299 — [PR Newswire, 2025-06-26](https://www.prnewswire.com/news-releases/hengbot-launches-sirius-an-ai-based-programmable-and-customizable-robotic-dog-for-consumers-302487927.html).
- Hengbot retired the v1.0 WebSocket docs because, among other reasons, the protocol "no longer matches current robots". It says to use reference material matching the installed firmware — [retirement notice](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/deploy_your_site.md).
- The head menu's System Information page reads out system details; System Self-check tests IMU, keys, battery, Wi-Fi driver and servos — [v1.0 UI guide](https://hengbot-dynamics.github.io/heng-docs/docs/tutorial-basics/quick_start_two).
- Some first-batch Japanese units lacked the Giteki radio mark, per a 2026-11-27 seller notice — [Mia, updated 2026-11-30](https://mia-cat.com/en/pet-robot/hengbot-sirius-review/) [S].

### Inferences
- Identify a unit by firmware version (head menu) and by original order tier, not by appearance.

### Gaps
- No published list of hardware revisions, and no method for telling editions apart physically.
- Not established whether developer access is locked by edition on 2026 units, or whether non-EDU units can be upgraded.

## Features and modes; app, account, subscription, cloud

### Takeaway
Motion, on-device modes and gamepad control appear to be local. Conversational AI needs a network and a third-party cloud. No Hengbot subscription was found, but no source explicitly rules one out.

### Cited Findings
- Control routes: touch UI, app, gamepad, voice, programming — [Makuake FAQ](https://www.makuake.com/project/siriusjp/).
- v1.0 head menu: color recognition, self-balancing, Freedom Mode (head tracks a face, legs semi-relaxed), Remote Control Mode, and Developer Mode, which suspends the UI so API programs can run — [v1.0 UI guide](https://hengbot-dynamics.github.io/heng-docs/docs/tutorial-basics/quick_start_two).
- The gamepad pairs by Bluetooth and needs Remote Control Mode active (v1.0) — [gamepad guide](https://hengbot-dynamics.github.io/heng-docs/docs/tutorial-basics/sparky_remote).
- Autonomous Mode picks postures and short behaviors from a simulated mood and whether someone is nearby — [Hengbot blog, 2026-12-03](https://hengbot.com/blogs/news/robot-dogs-for-adults) [V].
- Self-balancing turns on automatically at startup; Hengbot says this does not mean the robot stays upright in every situation — [Hengbot blog, 2026-11-03](https://hengbot.com/blogs/news/how-robot-dogs-walk) [V].
- Motion creation: drag-to-teach, natural-language instructions, and keyframe editing in Creator Studio Pro/Blender — [Makuake](https://www.makuake.com/project/siriusjp/) [V].
- Web controls only play saved actions. Editing a move needs Windows or Linux, USB-C, Blender 4.3.2, Hengbot's project files and plug-ins, and basic Python. A simulator is promised but not open — [Hengbot blog, 2026-12-19](https://hengbot.com/blogs/news/how-to-program-a-robot-dog) [V].
- Personalities, voice packs, face animations and RGB lighting are customizable — [PR Newswire](https://www.prnewswire.com/news-releases/hengbot-launches-sirius-an-ai-based-programmable-and-customizable-robotic-dog-for-consumers-302487927.html) [V].
- LLM provider: OpenAI per [CNET, 2025-06-26](https://www.cnet.com/tech/mobile/this-1299-robot-dog-plays-soccer-dances-and-can-evolve-with-ai/); Amazon's LLMs per [TechRadar, 2025-12-04](https://www.techradar.com/computing/i-went-hands-on-with-hengbot-sirius-an-ai-robot-that-left-me-wanting-more). The current policy names none.
- Voice, transcripts and images may go to, and be stored on, a third-party AI cloud when a connected AI service is activated; supported offline functions stay on the device — [Hengbot privacy policy](https://hengbot.com/policies/privacy-policy) [V]. Face recognition is said to run on-device — [Makuake](https://www.makuake.com/project/siriusjp/) [V].
- Voice commands needed Wi-Fi in 2025 — [Gizmodo](https://gizmodo.com/this-robot-dog-is-as-good-at-walking-as-i-am-at-being-a-robot-dog-2000623865) [I].
- No Google Home, Amazon or Apple Home support as of December 2025 — [TechRadar](https://www.techradar.com/computing/i-went-hands-on-with-hengbot-sirius-an-ai-robot-that-left-me-wanting-more).
- One backer reportedly ran speech recognition and a local LLM on a Mac to drive the robot — [Mia, quoting Kickstarter comments](https://mia-cat.com/en/pet-robot/hengbot-sirius-review/) [S].

### Inferences
- "Offline" and "cloud" vary by function. Test each needed feature with internet access removed.

### Gaps
- Whether the current app or first activation requires an account. Warranty starts at "first activation", but the process was not visible.
- No App Store or Google Play listing was found by search; similarly named "Sirius" apps are unrelated.

## Company and evidence of support

### Takeaway
Hengbot (恒之未来) is a small 2022 startup from the XbotPark incubator network. It was active in December 2026, with new funding reported in July 2026. Consumer sales had not reopened, and no public firmware changelog was found.

### Cited Findings
- The Chongqing company was registered 2022-07-26 — [Inside China AI, 2026-11-26](https://insidechinaai.com/hengbot/). The website operator, Hengbot Innovation Ltd, lists a Bao'an, Shenzhen address — [legal notice](https://hengbot.com/pages/legal-notice).
- Founder Song Peiheng (宋佩恒): Chongqing University mechanical engineering, formerly Peng Cheng Laboratory. Co-founder Kang Xiaohu (康啸虎): sales and channels — [Tencent News, Aug 2024](https://news.qq.com/rain/a/20240812A08MVN00). Song was named CEO in the [June 2025 release](https://www.prnewswire.com/news-releases/hengbot-launches-sirius-an-ai-based-programmable-and-customizable-robotic-dog-for-consumers-302487927.html).
- Funding: angel round from XbotPark's fund, March 2023 — [Inside China AI, citing 36Kr](https://insidechinaai.com/hengbot/). A "ten-million-yuan-level" (千万级) round led by Li Zexiang's Clearwater Bay fund, August 2024 — [Tencent News](https://news.qq.com/rain/a/20240812A08MVN00). "Tens of millions of yuan" from a Keli Sensing-linked Ningbo fund on 2026-07-16, for mass production and AI — [HzAi, 2026-07-17](https://www.hzai.com/found/article/view/648) [S, single source].
- Kickstarter: $912,768 from 1,150 backers — [Hengbot](https://hengbot.com/); ran 10 July to 24 Aug 2025 — [Mia, citing BackerKit](https://mia-cat.com/en/pet-robot/hengbot-sirius-review/).
- Deliveries were planned from October 2025 — [CNX Software](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/). A second batch of about 285-300 was with the shipper in March 2026 — [Valumech](https://valumech.com/models/hengbot-sirius) [S]. By May 2026 most rewards had reportedly shipped, with about 60 remote orders clearing customs — [Dreaming of Robots](https://dreamingofrobots.com/robot/hengbotsirius) [S].
- Hengbot support said sales would resume in the US and Europe in November 2026 — [Dreaming of Robots](https://dreamingofrobots.com/robot/hengbotsirius) [S]. The site was still waitlist-only on 2026-12-31 — [product page](https://hengbot.com/pages/hengbot-sirius-ai-dog-robot).
- Activity: docs repo commits on 2026-08-18 and 2026-11-05 — [GitHub](https://github.com/Hengbot-Dynamics/heng-docs/commits/main); blog posts through 2026-12-19 — [Hengbot blog](https://hengbot.com/blogs/news). The public `hengbot-api` repo was last pushed 2024-11-28 — [GitHub](https://github.com/Hengbot-Dynamics/hengbot-api).
- Hengbot states the full hardware and software stack is not represented as open source — [legal notice](https://hengbot.com/pages/legal-notice). TechRadar had reported it would ["essentially launch open source"](https://www.techradar.com/computing/i-went-hands-on-with-hengbot-sirius-an-ai-robot-that-left-me-wanting-more).
- Direct-store warranty: one year from first activation, with one complimentary hardware replacement service. Chargeable damage can include drops, impact, liquid, blocking movement, dragging legs, unsuitable loads, and control software exceeding published operating limits. Permitted official creator tools do not automatically void it — [return policy](https://hengbot.com/pages/return-refund-policy).
- Red Dot 2025 design award — [Red Dot](https://www.red-dot.org/project/sirius-81198), [Inside China AI](https://insidechinaai.com/hengbot/).

### Inferences
- `hengbot-api` predates the shipped product and the retired v1.0 protocol, so treat it as legacy until checked against a robot.

### Gaps
- No official firmware release notes found. Version "2.4.8" is known only through a quoted backer comment.
- Headcount, units shipped and the relationship between the Chongqing and Shenzhen entities were not found.

## Independent reviews vs marketing; limits and handling

### Takeaway
Hands-on reviewers liked the motion hardware but reported frequent falls; Gizmodo also hit Wi-Fi and voice problems. Both reviews date from 2025, so current firmware may behave differently. For motion programming, plan for falls, heat cut-outs and no hardware emergency stop.

### Cited Findings
**Reviews**
- Gizmodo, July 2025, 2.5/5, demo unit without the later OTA update: falls often, cannot right itself, trips on forward or sideways inputs especially in autonomous mode, and would not join Wi-Fi. Voice was seen only in a live demo and was inconsistent. It tracks faces but cannot follow you. Praised the actuators — [Gizmodo](https://gizmodo.com/this-robot-dog-is-as-good-at-walking-as-i-am-at-being-a-robot-dog-2000623865) [I].
- TechRadar, 2025-12-04, in-person demo: a "shockingly high" number of falls, no self-charging, no IP rating, few touch sensors; better suited to developers than families — [TechRadar](https://www.techradar.com/computing/i-went-hands-on-with-hengbot-sirius-an-ai-robot-that-left-me-wanting-more) [I].
- Backer comments, as quoted by Mia (which sells a competing robot pet): praise for build and movement; complaints about missing remotes, app, EDU materials, slow support and pairing. One said "The 2.4.8 update essentially bricked my robot" — [Mia, 2026-11](https://mia-cat.com/en/pet-robot/hengbot-sirius-review/) [S].

**Claims vs findings**
- The Makuake page says ToF sensing lets it follow you — [Makuake](https://www.makuake.com/project/siriusjp/) [V]; Gizmodo's 2025 unit could not — [Gizmodo](https://gizmodo.com/this-robot-dog-is-as-good-at-walking-as-i-am-at-being-a-robot-dog-2000623865) [I].
- Hengbot claims inclined walking and slope climbing, with no slope rating — [Hengbot blog, 2026-11-03](https://hengbot.com/blogs/news/how-robot-dogs-walk) [V]. It told CNET the robot is mainly for flat indoor surfaces — [CNET](https://www.cnet.com/tech/mobile/this-1299-robot-dog-plays-soccer-dances-and-can-evolve-with-ai/).

**Handling and safety**
- Start on stable, level ground in the correct initial pose; avoid drops and impacts — [v1.0 manual](https://hengbot-dynamics.github.io/heng-docs/docs/intro).
- Hot motors disable themselves and resume after cooling — [v1.0 manual](https://hengbot-dynamics.github.io/heng-docs/docs/intro). Motors may need a cooling break even with a fresh battery — [Hengbot blog, 2026-12-13](https://hengbot.com/blogs/news/how-much-is-a-robot-dog).
- Disabling torque makes the robot collapse; removing the torque limit can injure someone or damage the robot (v1.0 API warning) — [Python API page](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/python_api.md).
- A network stop is not an emergency stop. `ACTION_STOP_ALL` (action playback) and `GAIT_STOP` (gait) are separate and handled by different services. Clear the area, attend the robot, and be ready to cut power. Never expose its ports to the internet or run the old samples — [retirement notice](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/deploy_your_site.md).
- The robot can move while a motion is being edited — [Hengbot blog, 2026-12-19](https://hengbot.com/blogs/news/how-to-program-a-robot-dog).
- Use the PD 30 W charger; keep dry and out of direct sun; do not puncture or disassemble. At low battery it barks, lies down and powers off — [v1.0 manual](https://hengbot-dynamics.github.io/heng-docs/docs/intro). Take a break when the battery indicator turns yellow — [Hengbot blog, 2026-12-03](https://hengbot.com/blogs/news/robot-dogs-for-adults).
- Do not post a swollen, damaged or overheating battery by ordinary parcel; contact support first — [return policy](https://hengbot.com/pages/return-refund-policy).

### Inferences
- A thermal cut-out in one leg mid-motion could cause a fall. Poll motor temperature if the firmware exposes it, and keep early tests short, slow and on a non-slip floor.
- Before any firmware update, record the current version and ask support for a recovery method, given the reported 2.4.8 failure.

### Gaps
- No motor cut-out temperature, duty-cycle limit or drop rating found. The current temperature and joint-replacement guides exist ([temperature](https://user.hengbot.com/en/heng-docs/user-manual/sirius-usage-temperature), [joints](https://user.hengbot.com/en/heng-docs/user-manual/joint-replacement)) but were offline; recheck after 2 January 2027.
- No long-term independent review or teardown found.
- Not readable: Kickstarter (403), Wayback Machine (429), aipetdog.com (bot check), the robotsaroundthehouse.com Sirius thread (bot check), and Hengbot's store product page (429).
- Searches covered: specs, reviews, battery, firmware and 2.4.8, app stores, actuator torque, Chinese company name and funding, Makuake, CNET/BGR, Reddit/YouTube owners, IFA 2026 and CES 2027.

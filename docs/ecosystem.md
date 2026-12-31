# SDKs, projects and community

Checked 2026-12-31. Full sourcing is in the [report](../reports/Hengbot%20Sirius%20programming%20guide.md) and `research_notes/`.

## Code

| Project | Use | Fit for this robot (2.4.5) |
|---|---|---|
| [sirius-control-panel](https://github.com/dspeers/sirius-control-panel) | Web panel over REST | Works; in `tools/` |
| [sirius-dev-kit](https://github.com/PHCsubOceana/sirius-dev-kit) | Protocol docs, simulator, action compiler, MCP server | Best reference, but measured on 2.5.x. Windows launchers |
| [sirius-voice-bridge](https://github.com/dspeers/sirius-voice-bridge) | Local voice control on Apple Silicon | Built on 2.4.8; needs a companion repo that is not public |
| [sirius-android](https://github.com/phichua/sirius-android) | Android app | 2.4.3 only |
| [hengbot-api](https://pypi.org/project/hengbot-api/) | Vendor Python package | **Do not use.** Retired generation, port 10710 |

No official SDK for current robots, robot model (URDF/MJCF), Home Assistant integration or standalone ROS bridge was found. The vendor simulator is not released.

## Documentation

- [Vendor portal](https://user.hengbot.com/en/heng-docs/intro): down on 2026-12-31, expected back January 2. Holds the Core API reference.
- [Dev kit API reference](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md): French, the most complete
- [explorations360](https://explorations360.com/en/sirius): owner site behind the dev kit
- [Older vendor docs](https://hengbot-dynamics.github.io/heng-docs/): v1.0 generation, mostly not applicable
- [FCC filing](https://fccid.io/2BZDURB01B): manual and internal photos

## People

- [Kickstarter comments](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun/comments): the only busy public venue, mostly complaints
- GitHub issues on the projects above: probably the best way to reach someone technical
- [Facebook group](https://www.facebook.com/groups/1861595994206289): private, about 3,400 members, quiet
- Discord: described as dead; no working public invite found
- [Backers' forum](https://sirius-backers.freeforums.net/): did not load
- Reddit: could not be checked
- Vendor support: support@hengbot.com

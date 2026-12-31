# Verification log and open questions

Add a dated entry whenever something is tested on this robot, then update the page it affects.

## 2026-12-31, firmware 2.4.5

- Found the robot at 192.168.2.152. The first attempt failed because a VPN had the route.
- Ports, read-only endpoints and version recorded in [robot.md](robot.md) and [rest-api.md](rest-api.md).
- `/ota/check` timed out. The robot's log confirms its request to the update server failed. `/ota/status` was `IDLE`, so nothing was installing.
- Control panel reviewed and started. The user drove the robot and reported success, with poor walking on a slippery floor.
- Saved the route map and action list to `docs/robot/`.
- Contract test: 10 of 11 passed. `ai/credentials/status` returned 404; that route is not in the 2.4.5 route map.

No motion commands were sent by Claude. SSH, WebSocket and UDP were not used.

## Open questions

1. Are `/transform/head` and `/transform/body` in degrees or radians?
2. Does the 2.4.5 WebSocket use uppercase or lowercase names?
3. What happens to walking when the connection drops? Test only with someone ready to catch it.
4. What do the gait modes change, and which copes best with a slippery floor?
5. Which edition and hardware batch is this?
6. Does any USB port enumerate on a Mac?
7. Does stock voice send audio to the cloud on 2.4.5?

## Next steps

1. First program: stand in place, look left and right, play one built-in action, read back status. It also answers question 1.
2. React to something, such as turning the head toward a detected face.
3. After 2027-01-02, recheck the vendor portal for the Core API reference, pose units and update guidance.
4. Ask Hengbot support for a recovery kit that matches 2.4.5.

# Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| All requests time out | VPN has the route (seen here), robot asleep, or a new address | See [connect.md](connect.md) |
| Pings work but it ignores commands after power-on | Face screen still locked (owner-reported) | Swipe up on the face screen |
| Command succeeds, nothing moves | Autonomy overriding, or the reply only means "accepted" | Pause behaviour, then check physically |
| Marches in place | Speed too low | Try 0.25 to 0.45 |
| Will not walk | `desktop` mode | Set `ground` |
| Slips or falls when walking | Slippery floor (seen here) | Mat or low-pile rug; try `slow` or `precision` gait |
| Weak or will not stand | Torque left at 200 by the panel's Sleep button | Use Wake, or restore torque |
| Camera black | Vision detection off | `POST /vision/detection {"enabled": true}` |
| `/ota/check` hangs or returns 409 | Vendor update server is down (seen here) | Read `/logs/ota_update_node` |
| Says "CHARGING" when unplugged | Known-wrong flag (seen here) | Use the sign of `current` |
| `/vision/faces` unavailable | No recent face (seen here) | Put a face in view |
| Tipped on its side | | Panel Recover buttons |
| Unresponsive | | Hold the back button 5 s, release, then hold 3 s (vendor manual) |

To dig deeper, list logs with `GET /logs` and fetch one with `GET /logs/{node_name}`. Useful ones: `core_api_node`, `robot_behavior_controller_node`, `action_player_node`, `network_config_node`. Log times are Asia/Shanghai, and lines written before the clock syncs after boot show wrong dates.

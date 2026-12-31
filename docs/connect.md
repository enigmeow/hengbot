# Connecting

## Normal connection

1. Put the robot on the floor, then hold the back button for 3 seconds to power on.
2. Swipe up once on the face screen. Owners report that remote commands do not wake it the first time.
3. Check it answers (from the Mac):

```bash
IP=192.168.2.152
curl --max-time 5 http://$IP:8088/api/v1/system/ping      # "message":"pong"
```

If the address changed, read it on the face screen under **Connection**, or look for hostname `hengbot` in the router's client list.

## If the Mac cannot reach it

1. `route -n get 192.168.2.152`. The interface should be `en0`. If it is `utun4`, a VPN is taking the traffic. This happened on 2026-12-31.
2. Turn the VPN off, or bind to the LAN: `curl --interface en0 ...`, `ping -b en0 ...`, `nc -b en0 ...`.
3. "Connection refused" means the robot is up but nothing listens on that port. A timeout suggests it is off, asleep or on another network, or a routing problem.

The router allowed traffic from the main LAN (192.168.1.x) to the IoT network, so the Mac does not have to join the IoT Wi-Fi.

## Joining a different Wi-Fi (vendor manual)

1. Make a Wi-Fi QR code with the network name and password.
2. On the face screen open the menu, then **Network**.
3. Hold the code in front of the camera, then read the address under **Connection**.

Menu gestures vary by firmware: swipe left from March 2026, long press from 2.5.2.

## Hotspot fallback (vendor manual)

**Setting**, turn on **Hotspot**, join `sirius_xx`, then open `http://192.168.233.1:5173`. The default password is in the vendor Usage Manual, section 5.3.1. The Mac may lose internet access while joined.

## SSH and ROS 2 (not tried here)

Owners log in as `root` on port 22, and this works on our robot. The password is deliberately not in these docs. No manual read so far gives owners the password; ask support@hengbot.com. Owners advise adding an SSH key and then changing the password, and warn that vendor update tools expect the original.

```bash
source /opt/ros/humble/setup.bash
source /root/sirius_ros2/install/setup.bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp      # without this, no nodes are listed
[ -f /root/cyclonedds.xml ] && export CYCLONEDDS_URI=file:///root/cyclonedds.xml
ros2 node list
```

Sources disagree on the ROS domain ID (33 or 37). Read it on the robot. Useful paths: `/root/VERSION`, `/root/sirius_ros2`, `/root/material/actions`.

## USB (not tried here)

No published USB programming steps were found. To see whether a port enumerates, compare `ls /dev/cu.*` before and after plugging in. Do not flash anything.

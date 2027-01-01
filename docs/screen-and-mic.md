# The screen and the microphone

Found on the dog, firmware 2.4.5, 2027-01-01.

## Screen

240x284 pixels, drawn by the vendor's `lvgl_gui_node`. Its commands are ROS 2 services, called on the dog itself after

    source /opt/ros/humble/setup.bash; source /root/sirius_ros2/install/setup.bash

| Service under `/lvgl_gui_node/` | Does | Tried |
|---|---|---|
| `show_toast` | Short message. `type` 0 info, 1 success, 2 warning, 3 error; `position` 0 top, 1 centre, 2 bottom | Accepted |
| `play_gif` | Plays a GIF from `absolute_path`. `loop_count` 0 repeats for ever, `x` and `y` -1 centre it, `hide_eye_layer` hides the eyes | Yes, seen by the user |
| `stop_gif` | Stops it. Empty `gif_id` stops all | Yes, by its log |
| `play_lottie`, `stop_lottie` | The same for Lottie animations | No |
| `show_dialog`, `show_selection_dialog` | Question with buttons, returns the answer | No |
| `show_ip_address`, `camera_display/toggle` | Shows the address, or its own camera picture | No |

- Touches are published on `/lvgl_gui_node/touch_state`.
- Leave `show_ota_update` and `confirm_ota_update` alone: they belong to firmware updates.

Example:

    ros2 service call /lvgl_gui_node/play_gif lvgl_ros2_gui/srv/PlayGif "{absolute_path: '/tmp/hello.gif', x: -1, y: -1, width: 0, height: 0, loop_count: 0, hide_eye_layer: true}"

## Microphone

- A USB device, ALSA card 1 "SmartIC Audio Device": 8 channels, 16,000 samples a second, 16 bit. What each channel carries is not known.
- The vendor's `wmix_audio_player_node` keeps it open but not recording, so other programs probably cannot open it.
- That program offers the services `record_control` (on/off) and `record_status`, and publishes the sound on `/audio_record`. REST has `/hardware/audio/record/control` and `/status`. Its status said `is_recording: true` while the message beside it said stopped, so read the message.
- **Tested 2027-01-01.** `/record_control` (`std_srvs/srv/SetBool`) started and stopped it, and `/audio_record` delivered one channel, 16,000 samples a second, 16 bit, in pieces of 20 ms. Level 20 to 55 in a quiet room, about 70 to 1645 with loud music beside the dog. Speech has not been tested yet.
- Open question: both times only about 73% of the sound arrived (9.6 s of 13.1 s), although the piece numbers had no gaps. So the vendor's program seems to lose some, which could spoil speech recognition.
- The vendor's `ai_interaction_node` and `core_api_node` listen to `/audio_record` too. Before recording, check that neither has a connection to the outside.
- Ask the user before every recording, and keep recordings out of git.

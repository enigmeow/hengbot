# Motors up close, and simulating the dog

Collected 2027-01-01. Our dog has firmware 2.4.5 with joint controller 2.5.9; the owner reports are from 2.5.5 with controller 3.50.3.

**Seen on our dog, reading only, 8 s while its own behaviour moved it a little:**

- `/device_modbus/read_buffer_view` gives 85 numbers about 118 times a second. **Numbers 20 to 33 are the 14 measured joint positions.** `/device_modbus/write_buffer_view` gives the commands, 0 to 13 in the same order.
- The joints followed their commands after about 0.1 s. Apart from that they were off by up to about 20 steps, 2 degrees if a turn has 4,096 steps. Joints that move clearly matched at 0.99 or better.
- 53 to 58 fit the battery: 7,956 mV, -1,470 mA, 1,950 mAh, 82 %. 73 to 83 change as often as the distance sensor. 34 to 45 are 12 numbers from 12 to 15, unknown.
- In a session with sit, stand, lie down, stand, the measured joints told the three poses apart clearly. Middle values of the 14, measured, at rest:
  - standing: 2111 2259 2141 1976 1807 1975 2011 2147 2014 2104 1968 2105 2056 1983
  - sitting: 2113 2033 2045 1980 2058 2059 1909 1861 2375 2184 2225 1726 2057 1748
  - lying: 2220 3446 2853 1849 646 1238 1849 2582 2846 2257 1514 1270 2059 1985
- At rest they were up to 33 steps, 3 degrees, off their commands. During moves the biggest miss was 370 steps.
- The 12 unknown numbers rose slowly from 12 to 15 just after the boot to 17 to 21 ten minutes later, so they may be temperatures.
- Which number is which joint is not known yet.
- The services `/scs_config/read_register` and `write_register` exist here. Neither was called.

The rest of this page has not been tried on our dog.

## How a command reaches a motor

Our helper or REST → vendor programs (ROS 2: actions, gait, leg geometry) → `modbus_driver` → serial line `/dev/ttyUSB0` inside the dog → ESP32 → 14 servos.

## Reading (owner reports)

| Where | What | State |
|---|---|---|
| ROS topic `/device_modbus/read_buffer_view` | 85 numbers without labels. [One owner's map](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_tof_coupe.md): 20 to 33 are the 14 joint positions, live; 34 to 47 are 14 signed values, speeds or currents; 0 to 19 are tilt and acceleration | On 2.5.5, and on ours, see above |
| ROS topics `/state_sensor/motor_sirius/position`, `/current`, `/temperature` | Per motor | In 2.3.6, [gone in 2.5.5](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/PUBLICATION_REST_AND_HEAT_EN.md). Not on ours either |
| ROS service `/scs_config/read_register` | Any register of one servo, such as its angle limits | The same owner has a script for it, and elsewhere says no read service exists in 2.5.5 |

Measured positions would show what the dog really does instead of what it was told: a slip, a blocked leg, being lifted.

## Writing

- **Safest: stay above the vendor's leg geometry.** `/transform/foot-point/*` and the ROS topics under `/kinematics/ik_subscriber/` take foot positions, and the vendor's program turns them into angles. Untested here.
- **Do not write to `/device_modbus/write_buffer_topic`, `set_modbus_write_buffer_array` or any servo register.** The same buffer carries the motor torque, and servo registers hold the servo's number, its bus speed and its angle limits. A wrong value can make the dog collapse or a servo unreachable.
- Two programs must never send on the serial line at once.

## Simulating it

**Isaac Sim and Isaac Lab** train walking in simulation, but not on this Mac: NVIDIA asks for [Linux or Windows and an RTX card with 16 GB](https://docs.nvidia.com/isaaclab/2.3/isaac-lab/local-installation). [MuJoCo Playground](https://github.com/google-deepmind/mujoco_playground) installs on a Mac; for training, [mjlab](https://github.com/mujocolab/mjlab) also wants an NVIDIA card.

All of them need two things we lack: a 3D model of the dog with sizes, weights and motor strength (none is public), and a way to send joint or foot targets many times a second. Measured joint positions come first, because they are also how one checks a model against the real dog.

**Running the dog's own system on the Mac.** Both processors are 64-bit ARM, so its programs should run in a virtual machine without translation. Our estimate, part by part:

| Part | In a virtual machine |
|---|---|
| Ubuntu 22.04, ROS 2, our helper | Should simply work |
| Vendor programs for actions, gait, leg geometry, REST | Probably, if they do not insist on the board's own libraries |
| ESP32 and motors | Need a stand-in at the other end of the serial line. The owner above found a setting for plain Modbus, which is documented, instead of the vendor's own protocol |
| Body, floor, falling | A physics program such as MuJoCo behind that stand-in |
| Camera, face screen, sound | Stand-ins or left out |
| The board's AI chip | No. Programs that need it stay off |

Steps, each useful alone: (1) Ubuntu, ROS 2 and our helper in a virtual machine; (2) the vendor programs, copied from the dog and kept on this Mac only; (3) a stand-in ESP32 that answers with the commanded positions; (4) a rough body in MuJoCo.

Our pretend dog (`sirius/fake.py`) imitates only the REST answers. It knows nothing about balance or slipping.

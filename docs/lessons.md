# What we think we have learned

Written 2026-12-31, after a day of moving the dog, watching it and hunting for the Wi-Fi silences. Numbers are in [verification-log.md](verification-log.md), short warnings in [gotchas.md](gotchas.md). "Sure" means measured here, more than once or in two ways.

## Why the dog goes silent

| What we think | How sure | Why |
|---|---|---|
| The fault is on the dog's side of the router | Sure | The Mac's pings to the router were never lost while those to the dog were |
| The dog's computer does not freeze | Sure | Its own log and local API kept going during silences |
| `network_config_node` causes the regular Wi-Fi scans | Sure | They stopped when it was paused and returned when it woke |
| A scan makes the dog unreachable | Fairly sure | Every scan recorded in the first long runs came with a silence |
| Endless Bluetooth searching causes much of the rest | Fairly sure | Pausing only the network program left 2.4 silences a minute; adding Bluetooth left 0.4. A second run of both gave 0.4 again |
| The two silences left come from scans on the hotspot's interface | Fairly sure | All of them, in two runs, ended at such a scan. Stopping those scans is not tested |
| Leaving both programs out at the start ends the silences | Likely | None in 6 min on 2027-01-01, seen from the Mac and on the dog. One run, with a better signal than before; to be repeated |
| Busy traffic holds scans off | Likely | Hardly any silences in busy tests, many in quiet ones. The mechanism is not known |
| Why the dog sometimes drops off and rejoins the Wi-Fi | Not known | |

## What we believed and had wrong

- **"Scans are not the cause."** Dismissed after one measurement whose own traffic probably hid them.
- **"Bluetooth makes no difference."** It was off for only 39 s of an 11-minute test, because the vendor's software brought it back.
- **"The access point rule causes the scans."** It looked convincing, but removing the rule changed nothing.
- **"Power saving is off until the restart."** Something had switched it on again.
- **"The hardware clock keeps time."** It forgets it at every reboot.

## How to test this dog

- **Check that a change is still in place during and after the test.** The vendor's software undoes things without saying so.
- **A test can hide the fault.** Measure with as little traffic as real use has, here one ping every 5 s.
- **Change one thing, then change it back.** An effect that also goes away again is far stronger evidence than a single before and after.
- **Two causes can hide each other.** Removing one helped only a little; removing both showed the effect.
- **Say beforehand which result would prove the idea wrong.** That ended two wrong theories quickly.
- **Compare parts of one run, not runs from different hours.** Access point, signal and power saving all change meanwhile.
- **Measure on the dog and on the Mac.** Each alone pointed to the wrong place at some time.

## Building for this dog

- **Put anything time-critical on the dog.** The Mac may ask, but must not be needed for stopping or for safety.
- **"Success" from the robot only means it heard us.** Check the legs' readings and the camera.
- **Long-lived programs are easy; undoing things safely is the hard part.** A systemd service restarted our helper after a kill and after reboots. Anything that changes the dog should undo itself when the Mac disappears.
- **Logging in is slow** (4 to 9 s), so keep one connection open.
- **Prefer temporary changes to the vendor's software over edits.** A restart then always gives a known state.

## Still to find out

- Whether the quiet radio holds up in longer sessions with moves. One of 28 s had no gaps.
- How much Bluetooth causes alone.
- Whether keeping the hotspot's interface from scanning removes the last silences.
- Whether Hengbot knows about this. Not reported yet.

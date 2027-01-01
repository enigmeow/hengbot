# Plan: watching the dog with a camera

**Goal:** code on the Mac that sees, live, what the dog is really doing, and compares it with what we asked for and what the dog reports.

**Why:** the dog's API describes what it was told to do. On 2026-12-31 it reported "idle" while getting up by itself. Nothing we had could see that.

## Principles

- The live code does the watching. Claude looks at saved frames and logs afterwards and cannot react to a fall.
- Seeing and moving stay separate. `vision/` only watches until stage 4. It never starts a move at any stage.
- "I can't see it" is a result of its own, never treated as "fine".
- No claim about speed or accuracy until it is measured with this camera and this dog.
- It does not replace a person within reach: the dog can take 2 to 3 seconds to stop.

## Recording from both sides

`python -m vision record` saves the webcam with its microphone, stamped with the Mac's clock, in `recordings/session_*/`. Options:

- `--dog-readings`: its commanded pose, what it is playing and its motion sensor, about 10 times a second or slower. Only reads.
- `--dog-camera`: also the dog's own video over one connection, and `combined.mp4` with both side by side. Its video needs vision detection, so this turns it on, and **off again at the end, whatever it was before**. It moves nothing.
- `--beep`: the Mac plays a short chirp 1 s after the start and 1 s before the end. Every microphone hears the same one, so their recordings can be lined up. The webcam's microphone heard both about 0.3 s after they were asked for, speaker delay included.
- `--seconds 30`, `--no-sound`, `--cue "words"` (spoken once everything is recording).

`python -m vision combine FOLDER --dog-delay 0.16` rebuilds the combined video. The stamps say when data reached the Mac, not when it happened. Not done yet: the dog's microphone. How to fetch or delete its recordings is not known.

With pretend cameras, a flash seen by both lines up within 0.1 s. **With the real webcam and its microphone** (10 s, 2026-12-31), one clap was heard within about a frame or two of the hands meeting; the sound's own stamps leave up to 0.08 s of doubt. 313 pictures, worst gap 150 ms, sound at 16 kHz. 

**First recording from both sides** (20 s, 2026-12-31, dog standing with its own behaviour on, no moves sent):

- Its video is 640x360, about 16 pictures a second, with gaps up to 0.28 s. 116 readings, one about every 0.15 s, no errors.
- It stretched by itself, and its camera swung down to the mat and back. From that alone, its video seemed 0.2 to 0.4 s late.
- A second recording, with claps in front of its nose, is more exact: hands that meet at 0 s in the webcam meet **0.12 to 0.19 s** later in its video (two claps). `combine` corrects by 0.16 s.
- Turning vision detection on once took over 4 s to answer, so that request now waits up to 20 s. A few minutes later a plain ping also went unanswered for 4 s; the next checks were normal. The cause is not known. **A stop sent during such a pause would be late too.**

## Privacy


- Sound recordings catch anyone talking nearby. Ask before recording sound, every time.
- The camera runs only while a command the user agreed to is running.
- Recordings stay in `recordings/`, which git ignores. Frames Claude looks at are sent to Claude. Keep people and private things out of view.

## Setup

1. Camera fixed, side-on, seeing the dog's **left** side (its head points left in the picture), with room above it for standing.
2. Plain light background, secured and clear of the mat. Move red, black and loose things out of view.
3. Clear the mat, then `.venv/bin/python -m vision background`. After that, don't touch the camera, background or lights. If anything shifts, do this step again.
4. Dog on the mat, then `.venv/bin/python -m vision watch` (`--seconds 20`, `--no-window`, `--no-video`). It saves a video, a log and a last picture in `recordings/`.

### Optional markers, for checking accuracy

Two printed markers of the same size:

| Marker | Where | Gives |
|---|---|---|
| 1, body | Flat on the left side of the body, upright, clear of legs, joints, vents and sensors | Height, tilt, movement |
| 0, floor | Standing upright on the floor, facing the camera, about as far away as the dog | Floor level, camera tilt |

The known marker size turns pixels into millimetres. This is only accurate side-on and at the marker's distance.

## First look, 2026-12-31: try without markers first

The C920 looks down on the dog on a black foam mat. One photo, dog switched off and lying down.

- **Colour does not separate the dog from the mat:** both are dark grey.
- **Fine detail does.** The mat is smooth and the dog is not. A simple detail filter outlined the whole dog, with a few bumps from its cable and a mat seam. Edges of the mat also showed up and were rejected because they touch the picture's border.
- Brightness was steady and the camera gave 29.6 frames a second. The first frames are nearly black. The filter took 300 ms a frame, unoptimised: too slow for live use as it is.

So the first choice is now no markers: compare each frame with a picture of the empty mat, then learn stand, sit and lie from frames labelled with the dog's own pose data. The printed markers stay as a way to check accuracy.

From above, position, direction and falls onto a side should be easy, but **height cannot be measured directly**. A lower, slanted or side view would show standing against lying better.

## Second look, 2026-12-31: side view, and the red rings

The camera now looks side-on from farther back: a good view with little behind the dog. The dog has a red ring on each left leg joint, which could give body tilt and height without printed markers.

Tried on one photo and worsened copies of it (dimmer, grainier, blurred):

- The rings are pinkish red and the wood floor is brownish red, so they can be told apart. The front ring always stood out.
- The back ring is washed out by glare. It scored about the same as the background (1.1 times it in the plain photo, less when blurred or grainy).
- Three versions of a ring finder failed. Two picked the wrong things in this photo, so none was kept.

**Conclusion:** do not search the whole picture for red. First find the dog by comparing with a picture of the empty mat, then look for the rings only on the dog. Also try 1920x1080 and softer light on the back ring.

## Third look, 2026-12-31: comparing with the empty mat works

With a white blanket behind the mat and a picture of the empty mat, tested on one real photo of the lying dog and worsened copies of it:

- The outline followed the whole dog, at 6 ms a frame. Nothing was found on the empty mat.
- Looking for red only inside the outline found both rings and nothing else in all 9 versions tried (dimmer, brighter, grainy, blurred, shifted).
- A bumped camera is noticed from 3 pixels up, by comparing the picture's corners.

`vision/outline.py`, `vision/rings.py` and `python -m vision background` / `watch` now do this. **Not tested yet:** live video, a moving dog, a standing dog, and naming stand, sit and lie. `watch` only says still, moving, no dog seen, or that the picture can't be trusted. The marker tools (`sheet`, `markers`) stay for checking accuracy.

## First live test, 2026-12-31: dog switched off, lifted by hand

20 seconds: about 11 s still, lifted by the body with an arm in view, put down.

- 599 frames, 30 a second, worst gap 102 ms. Delay from the real movement to the answer is not measured.
- Before the lift: "still" throughout, both rings in every full second, tilt steady at 2.7 to 3.2 degrees.
- The lift was noticed. **No tilt was measured during it:** skin looks like ring red, so the finder saw too many candidates and gave no answer, as it should.
- After it was put down, the live program flickered between still and moving. Patches of mat were right at the outline's limit. Fixed: a stricter outline, and motion now compares the picture itself, not the outline.
- Replaying the saved video through the fixed code gives one long "moving" for the lift, and three wrong ones of 0.07 to 0.17 s. The fix has not been run live.
- Saved video dulls the red, so replays score rings lower than live.

## First recording of the dog moving, 2026-12-31: it switched on and stood up by itself

150 seconds, nothing sent to the dog. The camera had shifted about 2 pixels since the empty-mat picture, so `watch` said "the camera has moved" almost throughout; the numbers below come from the saved video with that shift removed.

- **Lying and standing look very different:** the top of the outline was at 308 to 316 pixels lying and mostly 120 to 160 standing. The body rings rose from about 500 to 268.
- The outline followed the standing dog's head, body and tail, but **loses the thin lower legs** against the dark mat.
- Standing, it counted as "moving" nearly all the time. This is real: in a later recording the movement dropped to nothing as soon as the program paused the dog's behaviour, and showed again during "look left".
- Rings were found in only about half the standing frames of the saved video, and once gave a false tilt (-73 degrees, rings 73 pixels apart instead of 175). A distance check is needed.

## Naming poses, 2026-12-31: works on the saved videos

`vision/pose.py` names standing, sitting and lying from the outline's height, shape and slope, or says "unsure". A name counts only after 0.3 s without a break. Scored on five saved videos of the real dog, against what is visible in them:

| Pose | Frames | Right | Unsure | Wrong |
|---|---|---|---|---|
| Lying | 1421 | 1421 | 0 | 0 |
| Standing | 3931 | 3729 | 202 | 0 |
| Sitting | 641 | 641 | 0 | 0 |

**Corrected on 2027-01-01** with 1,555 pictures from 14 films, each compared with the pose the dog reported itself: sitting from a slope of 42° at any distance (seen 46 to 66°, other poses at most 34°), and a dog wider than 0.42 of the picture is never called standing. All 111 pictures of sitting are now named right, before it was 72. No lying dog is called standing any more; before, 34 pictures from too close were.

**These numbers flatter it.** The limits were chosen from the same videos: one dog, one camera spot, one session and only one sit. A new recording made afterwards, one real "sit then stand", was named correctly: standing, sitting, standing. Since then it has also run live, and checks every move of `tools/watched_session.py` (see [gotchas.md](gotchas.md)). Stretching, falling and lying on its side come out as unsure at best; none of them has been checked properly.

Also changed:

- Camera shifts up to 8 pixels are corrected; more is reported. In these videos the shift was 2 to 3 pixels, and the false "camera has moved" is gone.
- The lower legs are joined to the outline again.
- The dog's lit eye counted as a third ring, which hid the leg rings whenever it was on. It is now left out, and rings must be a believable distance apart. Rings are still missed in some views, so poses do not depend on them.

## Stages

Each stage must pass before the next starts. **Now:** stage 0 passes, for markers and for the outline and rings. Stage 1 is partly done: still and moving work live, but tilt while lifted and delay are not measured. Because the markerless method came first, most of stage 5 is being done early: poses are named from the outline.

| Stage | Build | Passes when |
|---|---|---|
| 0. Drawn video | Camera reader, marker tracking, naming of states, log, recording | Tests pass on computer-drawn scenes, including blocked and missing markers |
| 1. Dog switched off | Live view with the real camera | Tilting and lifting it by hand gives matching angles and heights; frame rate and delay measured |
| 2. Dog moving, watch only | Record every test move; log camera, command and dog side by side | It names stand, sit and lie correctly for moves the user confirms by eye |
| 3. Agreement check | Refuse to **start** a move if camera and dog disagree | A staged disagreement is refused; no false refusals in a normal session |
| 4. Stop on trouble | Send stop on a fall or on leaving the area | Tested in simulation, then with a harmless staged trigger; false stops counted |
| 5. No markers | Train a pose recogniser on frames labelled by stages 1 to 3 | Matches the markers on sessions it was not trained on |
| 6. Improving moves | Try gentle custom moves, measure slip and wobble, adjust | Separate plan and agreement first |

## States

These are the marker version's states (`vision/states.py`). `watch` uses standing, sitting, lying and unsure from `vision/pose.py`. Standing, sitting, lying, moving, fallen, not visible, and other. Height is measured against a standing reference taken at the start. Expected values come from the dog's own action files (`sirius/poses.py`): lying is 121 lower than standing, sitting is 82 lower with the nose up about 35 degrees. Limits are first guesses until stage 2.

## Known risks

- The outline includes some mat and shadow around the dog, so its box is slightly too big. The cable can join it.
- Two rings are only visible from the dog's left side; turned away, there is no tilt.
- People or hands in the picture become part of the outline, or are followed instead of the dog.
- A side marker cannot tell a dog lying on its side from one turned away. Both show as not visible. A second marker on its back or a second camera may be needed.
- Markers can come loose or be blocked by a leg.
- Motion blur in dim light.
- A stop halfway through a move may be worse than letting it finish. Stage 4 has to settle when to stop.

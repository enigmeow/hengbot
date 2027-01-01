# Seeing without a fixed background, and driving by the dog's own camera

Researched 2027-01-01. A plan, nothing built yet. What exists today: [vision-plan.md](vision-plan.md).

## What we need

1. **From outside:** find the dog and its pose in any room, light and camera position.
2. **From the dog:** see free floor and obstacles in its own video (640x360, measured about 16 pictures a second with gaps up to 0.28 s, about 0.16 s late).

## What others use

| Way | For us |
|---|---|
| Small trained model that outlines one kind of object, such as [RF-DETR-Seg](https://rfdetr.roboflow.com/latest/) | **Best fit for 1.** Apache 2.0, trainable on our own pictures. Smallest: 33.6 M parameters, 9.9 ms a picture on an M4 Max. An Nvidia card is recommended for training; training on a Mac is mentioned, not shown |
| The same with body points (keypoints) | Later, for the pose from any side. RF-DETR's version is a preview; own points are allowed |
| Large model that takes words, [SAM 3](https://github.com/facebookresearch/sam3) | Only to make labels. 848 M parameters, asks for an Nvidia card, access on request, own licence that does not say what holds for models trained on its output |
| macOS's built-in subject cut-out | Tried on 5 of our pictures: 2 clean, 1 with the blanket included, 2 found nothing. About 25 ms. Not reliable alone |
| Joint angles of a known robot from one picture: [DREAM](https://www.ri.cmu.edu/app/uploads/2020/03/dream_icra2020_final.pdf), [RoboPose](https://arxiv.org/pdf/2104.09359v1.pdf) | Made for robot arms, need a 3D model of the robot; none is public for Sirius |
| Ready data for robot dogs seen from outside | None found |
| Learned driving from pictures: [GNM, ViNT, NoMaD](https://github.com/robodhruv/visualnav-transformer) | MIT. Follow a route shown before, but bump into things: [a 2026 comparison](https://arxiv.org/html/2603.25937) blames missing understanding of geometry |
| The same plus explicit distances, [SemGeoNav](https://arxiv.org/html/2606.16400) | With several obstacles 80% success, against 40% (ViNT) and 0% (NoMaD); 10 to 20 tries each, with a depth camera |
| Depth from one ordinary picture, [Depth Anything 3 Small](https://huggingface.co/depth-anything/da3-small) | **Best fit for 2.** Reported as Apache 2.0, [Core ML version](https://huggingface.co/mlboydaisuke/Depth-Anything-3-Small-CoreML) exists. Gives no true distances; the dog's 4x4 distance sensor can supply the scale |

**The dog's own chip (RDK X3):** the vendor calls its [model collection](https://d-robotics.github.io/model_zoo_doc/en/rdk_x3_guide) for it archive-only. It has one outlining model (YOLOv8n-seg, 27 pictures a second) and none for depth or floor. So heavy work runs on the Mac, and only a simple stop on the dog.

## What we have to start from

- About 45 films, all in one room with the same blanket, and 20 logs of the dog's readings, 6 of them with sitting. Too little variety to train or to test a model for other places.
- **The pose the dog reports is the one it was told to take, not a measurement.** 222 readings in one sit were identical. It cannot show that the dog slipped, was lifted or was turned.
- **The tilt sensor does measure the body.** In the one session with a stretch it read a lean of about 30 degrees when 29 were commanded (opposite sign). Sitting is commanded at 35 degrees. Lying and standing are both level, so tilt cannot tell those two apart.
- The 4x4 distance sensor answers in about 5 ms, 31 ms at worst (30 requests on the dog). Standing, its lowest row sees the floor 200 to 236 mm away. When standing, its last rows gave the shortest distances, probably the floor. If so, they follow the body's height and could tell standing from lying.
- The vendor says the motors have position encoders. REST does not offer the values, and we saw no topic named for them. They are unlabelled in `/device_modbus/read_buffer_view`, confirmed on ours on 2027-01-01, see [motors-and-simulation.md](motors-and-simulation.md).
- `vision/markers.py` finds printed markers and measures height and tilt. Tested on drawn scenes only, and only for side views with the head left: it is flat 2D arithmetic.
- Today's check names a pose only side-on, head left, at one distance. It cannot label other views.

## Plan (draft 4, after two reviews)

Simplest first. A trained model is now the last resort, not the start.

**0. Close gaps in our own code.** *Done 2027-01-01 and used on the real dog; the refusals are tested on the pretend dog only.* `Controller.resume` (standing up without a restart) compares only the commanded pose, plus "not tipped more than about 66 degrees".
- Save the measured direction of gravity with the pose and compare it, as a median over 1 to 2 s, limit about 5 degrees. Single readings were up to 7 degrees off in tilt and 10 in roll while the dog swayed.
- Save and compare robot mode and motor mode too. Whether its own behaviour is still paused cannot be read.
- The helper resumes for any program that says "prepare". Make it something the program must ask for, so that only `tools/watched_session.py`, which asks the camera first, gets it.
- A dog moved or turned while level still passes. So: if anyone handled the dog, restart it instead. A person stays beside it.

**1. Ask the dog's own sensors.** *Done once, 2027-01-01: yes. Tilt shows sitting (-39°), the lowest rows of the distance sensor tell standing (200 to 236 mm) from lying (31 mm). One session in one place; next, other places and something close in front.* Add tilt, distance sensor and battery current to what the helper reports so that every session logs them (*installed 2027-01-01*). Then one watched session of stand, sit, lie, stand. No ROS topic on the dog carries measured leg positions (looked 2027-01-01). The question was whether the dog can tell its three poses without any camera.

**2. Printed markers,** side views first. No training, no empty photo, any background, and a hidden marker means "unsure".
- Size: the smooth strip on its side is about 50 x 20 mm and curved. So 0.5 to 0.75 inch, not 40 mm. See the table.
- Film at 1920x1080 (the webcam gives it at about 29 pictures a second; we have used 1280x720).
- Matte, flat, with a white edge. Accept only our own numbers: small simple markers are also "found" in clutter.
- One on the body and one on each upper leg on that side: the angle between them might tell standing from lying without a marker on the floor. An idea, untested.
- Other directions need a calibrated camera and 3D arithmetic per marker. Front and rear views will often be "unsure".
- First check by hand, with the dog switched off.

Found in 25 tries each, drawn into a saved picture with blur, noise and compression, seen straight on / turned 45 / turned 60 degrees. Real prints will do worse. Size is the whole sticker with its white edge.

| 1920x1080 | 0.5 inch | 0.75 inch | 1 inch |
|---|---|---|---|
| 4x4, dog at the back of the mat | 96 / 76 / 16 % | 100 / 100 / 92 % | 100 / 100 / 100 % |
| 4x4, nearer | 96 / 100 / 72 % | 100 / 100 / 100 % | 100 / 100 / 100 % |
| AprilTag 36h11 (stricter), back | 100 / 48 / 0 % | 100 / 100 / 96 % | 100 / 100 / 100 % |
| AprilTag 36h11, nearer | 100 / 100 / 48 % | 100 / 100 / 100 % | 100 / 100 / 100 % |

At 1280x720 half an inch is not usable at the back of the mat (28 % straight on for 4x4).

**3. Test both together** in two places not used for tuning. Count placements, not pictures: pictures of one resting dog are not independent. Also include cases that must give "unsure": dog on its side, held, half-way, partly hidden, a hand or cat in front. Pass: no wrong name at all. With 24 placements that only shows an error rate under about 12%, so a person stays beside the dog.

**4. Only if markers turn out to be a nuisance: train a model** to find the dog without them. Labels by eye or from the markers, never from the commanded pose. It must be able to say "none of these", because a plain classifier always picks a name.

**Driving by the dog's own senses** does not depend on 2 to 4:

- **A.** Measure the distance sensor: direction, delay, black mat, shiny floor, glass, something cat-sized, the edge of a step. The first part comes with stage 1.
  *Begun 2027-01-01: a large box was seen in every reading from 12 to 2 inches, and answers take about 5 ms. The other things are still to do.*
- **B.** A stop on the dog itself from that sensor. It must work without Mac and Wi-Fi: the link has gone silent for 2 to 12 s. Before any other driving. It has to subtract the floor it normally sees. It can be tested standing, with an object moved by hand. It presumably looks forwards, so walking backwards stays unguarded.
  *Written 2027-01-01, and seen working on the real dog the same day with a box, in steps of 1 second: before and during a walk forwards, `sirius/controller.py` refuses or ends it if something is nearer than 450 mm in the upper two rows (350 to 450 must last 0.25 s) or 100 mm in the lower two, if it sees no floor, or if the sensor is silent or keeps showing the same picture for 0.5 s. It runs on the dog, in the helper. Dark and shiny things are untested. **It is no protection from an edge:** it sees the floor only just ahead of the feet, so that check is only good for not starting there.*
- **C.** Walking forwards on the mat. *Done on the real dog: `forward` in `tools/watched_session.py`, one step of 0.5 to 1 s, 3 to 5 cm. Each step turned it 4 to 5 degrees right.* First on the real dog: how far does one step go, and how long does it take to stop?
- **D.** Only watching: free floor drawn over the dog's video from a depth model. Likely weak spot: a shiny floor seen from about 15 cm up.
- **E.** Stop, look, one short step, stop, look again.
- **F.** Keep it on course (the user's idea: it turns a little while it walks). Pick a target in the dog's own picture, take one step, stand still, find the target again, and turn by the difference before the next step. Two sources:
  - *How much did it turn?* Its own sense of direction. It held within 0.1 degrees over a session at rest, with one odd reading of 3 degrees. The helper reports it as `heading`, so every walk will show the drift per step.
  - *Where is the target?* Its camera, because a heading says nothing about a step to the side. Tried on one saved film: between two looks from the same posture the target was found again (about 120 agreeing points, same result there and back). After sitting or lying down it mostly was not, because something close hid it, and the check said so each time. On made-up turns of 2 to 30 degrees it was off by 1.8 degrees at most, assuming a 70 degree wide view. Not tried: a real step.
  - Needed for it: short turns on the spot (`/gait/move/turn-left` and `-right`). *Written 2027-01-01, pretend dog only.* The dog guards each turn itself: 1 second at most, it ends after 45 degrees, with something nearer than 250 mm to its distance sensor, if it tips, or if the Mac goes quiet. The Mac asks for a short turn, lets it stand still, reads the heading, and corrects, until it is within 3 degrees (`face` in `tools/watched_session.py`). If it turns the wrong way, the session ends.
  - First on the real dog: does left turn it left, how many degrees does half a second give, and does it stay in its place?

## Ideas dropped

- The red rings as markers: found in only about half of the standing pictures.
- A background photo that updates itself: a resting dog would become background.
- "The dog's own report must agree" as proof of anything physical.

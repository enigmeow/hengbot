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
- **The tilt sensor does measure the body.** In the one session with a stretch it read a lean of about 30 degrees when 29 were commanded (opposite sign). Sitting is commanded at 35 degrees. Lying and standing are both level, so tilt cannot tell those two apart. No sit or lie has been logged with it yet.
- The 4x4 distance sensor has never been logged in a session. Which way it points is not known.
- The vendor says the motors have position encoders. REST does not offer the values. Whether a ROS topic on the dog does is not known.
- `vision/markers.py` finds printed markers and measures height and tilt. Tested on drawn scenes only. On our films the dog is 430 to 580 of 1280 pixels wide, so a 40 mm marker should be large enough.
- Today's check names a pose only side-on, head left, at one distance. It cannot label other views.

## Plan (draft 3, after a first review)

Simplest first. A trained model is now the last resort, not the start.

**0. Close a gap in our own code.** `Controller.resume` (standing up without a restart) compares only the commanded pose, plus "not tipped more than about 66 degrees". Save the measured direction of gravity with the pose and require it within a few degrees. A dog turned or moved while level still passes, so only `tools/watched_session.py`, which asks the camera first, may use it, with a person beside the dog. Today nothing else does.

**1. Ask the dog's own sensors.** One watched session of stand, sit, lie, stand, logging tilt and the distance sensor. Look on the dog, only reading, for measured leg positions. Question: can the dog tell its three poses without any camera?

**2. Printed markers.** One on each side of the body, one on its back, one on the mat. No training, no empty photo, any background, and a hidden marker means "unsure". First check by hand, with the dog switched off, that they are found at different places, angles and light.

**3. Test both together** in two places not used for tuning. Count placements, not pictures: pictures of one resting dog are not independent. Also include cases that must give "unsure": dog on its side, held, half-way, partly hidden, a hand or cat in front. Pass: no wrong name at all. With 24 placements that only shows an error rate under about 12%, so a person stays beside the dog.

**4. Only if markers turn out to be a nuisance: train a model** to find the dog without them. Labels by eye or from the markers, never from the commanded pose. It must be able to say "none of these", because a plain classifier always picks a name.

**Driving by the dog's own senses** does not depend on 2 to 4:

- **A.** Measure the distance sensor: direction, delay, black mat, shiny floor, glass, something cat-sized, the edge of a step. The first part comes with stage 1.
- **B.** A stop on the dog itself from that sensor. It must work without Mac and Wi-Fi: the link has gone silent for 2 to 12 s. Before any other driving.
- **C.** Walking forwards on the mat. Our program has only ever walked backwards, and the camera presumably looks forwards.
- **D.** Only watching: free floor drawn over the dog's video from a depth model. Likely weak spot: a shiny floor seen from about 15 cm up.
- **E.** Stop, look, one short step, stop, look again.

## Ideas dropped

- The red rings as markers: found in only about half of the standing pictures.
- A background photo that updates itself: a resting dog would become background.
- "The dog's own report must agree" as proof of anything physical.

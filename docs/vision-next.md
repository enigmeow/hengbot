# Seeing without a fixed background, and driving by the dog's own camera

Researched 2027-01-01. A plan, nothing built yet. What exists today: [vision-plan.md](vision-plan.md).

## What we need

1. **From outside:** find the dog and its pose in any room, light and camera position.
2. **From the dog:** see free floor and obstacles in its own video (640x360, 25 pictures a second, arrives about 0.16 s late).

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

- 47 films, all in one room with the same blanket; the camera moved once. About 15 sessions with the dog's own pose, and only 5 of them contain sitting. Splitting these pictures at random into training and test would flatter any model.
- The pose the dog reports is probably the one it was *told* to take, not a measured one: owners say so, and after 4 minutes of sitting every number was still identical. So it is a good label only if someone has looked, and it does not prove that the dog really moved. The camera and the tilt sensor are the only independent witnesses.
- Today's check works anywhere with a still camera and a fresh empty photo, side-on. So it can label new places for us.
- Mac: M1 Max, 64 GB. Nothing for training is installed.

## Plan (draft 2, before review)

**Stage A, test clips first.** Six places or camera spots: other light, floor, distance, clutter, one with dark things in view. In each: empty photo, then standing, sitting and lying; in each pose a person turns the dog by hand to four directions, so few moves are needed. Two spots are kept for testing only and never trained on. Also clips without the dog, with a person, a cat and dark bags.

**Stage B, no training.** Run a ready-made detector on all clips. Ready-made models know people and cats: use that to refuse a move while a hand or the cat is in the picture. Measure how often it finds the robot at all.

**Stage C, train.** A small outlining model on outlines from today's check, each sheet of labels looked at by eye, with the dog pasted onto other backgrounds. Then name the pose from the cut-out dog with a small classifier that may say "unsure".

**Stage D, side by side.** Both checks run during normal sessions; only the old one decides. Switch when, on the two unseen spots: no wrong pose name that lasts 0.7 s, "unsure" in at most 1 of 10 resting poses, at least 10 pictures a second on the Mac. Before every move the dog's own report must agree as well.

**Stage E, the dog's own camera and distance sensor.**
1. Measure the 4x4 distance sensor: delay, rate, black mat, shiny floor, glass, a cat-sized thing, the edge of a step.
2. A stop on the dog itself from that sensor: refuse or end a walk. No Mac, no Wi-Fi, no learned model.
3. Only watching: free floor drawn over the dog's video, from a depth model. Scale from the distance sensor and from the known height and tilt of the camera.
4. Stop, look, one short step, stop, look again. Nothing is decided while it walks, so the delay of the video does not matter.
5. Following shown routes, only after that.

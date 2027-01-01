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

## Plan

1. **Train a small outlining model on our own films.** The labels are free: today's method outlines the dog wherever the background was good, and the dog reports its own pose. Paste the cut-out dog onto many other backgrounds, so that it does not learn our blanket.
2. **Film about ten short clips elsewhere:** other spots, light, distances, sides, with people and other dark things in view. Keep some only for testing.
3. **Run old and new side by side.** The new one takes over when it is at least as good on clips it has never seen, with the camera moved. "Unsure" stays allowed, and the dog's own pose must still agree.
4. **Dog's camera, only watching:** depth plus the distance sensor give a map of free floor. Draw it over the video and compare it with the webcam.
5. **Driving in short steps** on the mat. The helper on the dog refuses or ends a walk when the distance sensor sees something close, without needing the Mac or Wi-Fi.
6. Following shown routes, only after that.

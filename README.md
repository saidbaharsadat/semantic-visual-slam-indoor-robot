# Semantic Visual SLAM for Indoor Mobile Robot Perception

Research software for indoor perception using YOLO instance segmentation, ORB-SLAM3 camera tracking, and person masking. The project includes an evaluated RGB-D semantic mapping pipeline and a later live Android-camera monocular SLAM prototype.

The live perception model is **YOLO26s-seg**. Development and experiments use Windows 11, Ubuntu 22.04 through WSL2, OpenCV, PyTorch, and a GTX 1650.

## Current achievements

| Component | Implemented work | Saved evidence |
| --- | --- | --- |
| RGB-D semantic mapping | TUM RGB/depth ingestion, 3D object observations, point-cloud fusion, and person filtering using estimated ORB-SLAM3 poses | Map figures, PLY outputs, CSV observations, and trajectory metrics |
| Live indoor perception | Android IP Webcam input, YOLO26s segmentation, indoor class selection, detection snapshots, object crops, and CSV logs | Local camera recordings and committed run summaries |
| Raw and annotated recording | Paired camera video and segmentation video from the same recording loop | November 11 dual recording |
| Shared-frame comparison | Unrestricted and indoor-filtered predictions on eight frames from one raw recording | Committed comparison CSV |
| Person-mask engineering check | YOLO person masks supplied to OpenCV ORB on 20 saved frames | Per-frame feature counts and comparison image |
| Live masked monocular SLAM | Original BGR frames plus an allowed-feature mask sent to a C++ ORB-SLAM3 receiver | Four viewer recordings, keyframes, source, and upstream patch |

The phone prototype uses preliminary camera intrinsics. Its sparse map and recordings demonstrate the integration. The saved tracking views include resets and fragmented maps. Live trajectory accuracy and tracking improvement still require calibrated, controlled measurements. The RGB-D benchmark supplies the numerical trajectory and reconstruction results below.

## Live camera and masked SLAM

~~~text
Android IP Webcam
        |
        v
Original BGR frame ---> YOLO26s instance segmentation
        |                         |
        |                  person exclusion mask
        |                         |
        +-------- frame + allowed-feature mask
                                  |
                                  v
                    C++ monocular ORB-SLAM3
                    System -> Tracking -> Frame -> ORBextractor
                                  |
                                  v
                    feature viewer, sparse map, keyframes
~~~

The mask excludes person regions and their dilated boundaries before ORB descriptors are computed. Indoor class selection controls which semantic labels are displayed and logged. The C++ front end receives the original image together with a separate mask.

[Live perception and recording guide](docs/live_perception.md) provides the recorder and offline analysis commands. [Live monocular build and run guide](docs/live_monocular_demo.md) provides the pinned ORB-SLAM3 patch, dependencies, build instructions, receiver, launcher, and preliminary camera settings.

![Saved live YOLO, person-mask preview, feature tracking and sparse-map views](docs/images/live_masked_slam.jpg)

Each view is a representative frame from its own recording. The source videos have different frame counts and recording clocks.

## Measured results

### TUM RGB-D trajectory and mapping

The original ORB-SLAM3 RGB-D run on `freiburg3_walking_xyz` matched **826 poses** to TUM ground truth. Rigid alignment gave **0.583068 m ATE RMSE**, with 0.512931 m mean, 0.447341 m median, and 1.178976 m maximum error. A separate `Camera.RGB=0` run gave **0.764347 m ATE RMSE**.

![ORB-SLAM3 estimated trajectory and TUM ground truth](docs/images/trajectory_comparison.png)

Both final semantic maps used the same estimated trajectory and 56 sampled frames at a frame step of 15.

| Metric | Unfiltered | Person-filtered |
| --- | ---: | ---: |
| Processed frames | 56 | 56 |
| Semantic observations | 328 | 328 |
| Raw 3D points | 251,323 | 181,231 |
| Voxel-downsampled points | 119,869 | 94,213 |

Person masking excluded **70,092 raw sampled points, or 27.89%**. This measures excluded geometry. Their shared upstream camera trajectory has the ATE reported above.

![Unfiltered semantic map using estimated ORB-SLAM3 poses](docs/images/unfiltered_matched.png)

![Person-filtered semantic map using estimated ORB-SLAM3 poses](docs/images/filtered_matched.png)

Of 255 static observations, greedy same-class spatial clustering associated 244 with 13 repeated clusters using a 0.6 m radius and at least three observations per cluster. The observation-weighted mean distance to cluster centroid was **0.206231 m**. Physical object identities have yet to be independently verified.

The earlier ground-truth-pose mapping baseline processed 55 frames and 319 observations. Filtering reduced raw points from 245,914 to 177,824 and downsampled points from 69,527 to 44,550. Its figures are [unfiltered](docs/images/tum_unfiltered_topdown.png) and [person-filtered](docs/images/tum_filtered_topdown.png).

### Person-mask validation

On 20 saved indoor frames, YOLO predicted people in three frames. The OpenCV ORB check counted **2,209 keypoints inside the dilated predicted person regions before masking and zero afterward**. Two heavily masked frames retained zero keypoints, illustrating the need to evaluate tracking continuity.

![Before and after feature exclusion on saved camera frames](docs/images/person_mask_validation.jpg)

The separate synthetic C++ ORB-SLAM3 extractor check found 1,203 unmasked features, including 585 in the excluded half. Masking retained 618 features, with zero inside that half. The OpenCV and C++ checks exercise different extractors.

### Indoor detection comparison

The eight sampled raw-video frames produced **31 detections in each mode**, with identical class lists for unrestricted and indoor-filtered predictions. This sample demonstrates shared-frame processing. More labeled examples are needed to measure precision, recall, and segmentation quality. The saved manual-label file currently contains one TV bounding box.

Compact CSV and JSON evidence is published under [docs/results](docs/results/). [Experimental history](docs/experiment_log.md) records the provenance and dates, and [milestones](docs/milestones.md) records the current development state.

## Install and run the RGB-D mapping pipeline

Python 3.10 or later is required.

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
~~~

For Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`.

Place the TUM sequence under `data/rgbd_dataset_freiburg3_walking_xyz`, or use its existing location in `~/slam_data`. The directory contains `rgb.txt`, `depth.txt`, `groundtruth.txt`, `rgb/`, and `depth/`.

~~~bash
python tools/make_associations.py \
  --rgb data/rgbd_dataset_freiburg3_walking_xyz/rgb.txt \
  --depth data/rgbd_dataset_freiburg3_walking_xyz/depth.txt \
  --output data/rgbd_dataset_freiburg3_walking_xyz/associations.txt

python tools/build_semantic_map.py \
  --config configs/tum_fr3_walking.yaml \
  --dataset ~/slam_data/rgbd_dataset_freiburg3_walking_xyz \
  --poses ~/slam_data/orbslam3_results/CameraTrajectory.txt \
  --output results/estimated_filtered \
  --frame-step 15 --filter-dynamic --preview-count 5
~~~

To reproduce the ground-truth baseline, supply the dataset's `groundtruth.txt` as `--poses`. Run with a separate output folder and omit `--filter-dynamic` for the unfiltered map.

Each mapping run writes `semantic_map.ply`, `object_observations.csv`, `frame_summary.csv`, and `run_metadata.json`.

Evaluate an exported trajectory with the saved evaluation tolerance.

~~~bash
python tools/evaluate_trajectory.py \
  --estimate ~/slam_data/orbslam3_results/CameraTrajectory.txt \
  --ground-truth ~/slam_data/rgbd_dataset_freiburg3_walking_xyz/groundtruth.txt \
  --max-difference 0.03

python tools/analyze_viewpoint_consistency.py \
  --observations results/estimated_filtered/object_observations.csv \
  --output-json results/estimated_filtered/viewpoint_consistency.json
~~~

## Repository contents

~~~text
configs/                 RGB-D mapping settings
docs/                    implementation guides and experimental history
docs/images/             saved research figures and demonstration previews
docs/results/            compact measured summaries and CSV evidence
live_demo/               live C++ receiver, Python bridge, settings, and ORB patch
src/semantic_slam/       reusable RGB-D semantic mapping package
tools/                   mapping, recording, comparison, and validation entry points
tests/                   geometry, point-cloud, and consistency tests
data/                    local datasets
results/                 generated experiment outputs
~~~

The existing demonstration videos are available through the [October dataset demonstration](https://github.com/saidbaharsadat/semantic-visual-slam-indoor-robot/releases/tag/demo-2026-10) and [November live demonstration](https://github.com/saidbaharsadat/semantic-visual-slam-indoor-robot/releases/tag/demo-2026-11-live). Full-resolution recordings, datasets, model weights, large PLY files, and local build products are stored in `~/slam_data`.

## Development and scope

~~~bash
python -m pip install pytest
PYTHONPATH=src pytest -q
~~~

GitHub Actions runs the Python tests on pushes to `main`. Separate workflows provide a TUM mapping smoke test and a pinned ORB-SLAM3 RGB-D build.

Current validation priorities are camera calibration, sufficient manual labels, controlled masked/unmasked trajectory evaluation, and synchronized recording timestamps. ROS 2, Gazebo, live RGB-D hardware, and a robot platform remain future integrations.

Original Python mapping code uses the repository's MIT license. The ORB-SLAM3 patch retains its upstream GPL-3.0-or-later terms. Licensing for the integration and linked executables is documented in the live-demo guide.

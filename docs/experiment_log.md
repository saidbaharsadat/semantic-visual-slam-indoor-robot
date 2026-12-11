# Experiment log

This record follows the saved source code and measured artifacts available on 11 December 2026. Dataset trajectory measurements, feature-exclusion checks, and live demonstration recordings answer different experimental questions.

## RGB-D benchmark history

| Date recorded in project history | Experiment | Pose source | Frames | Raw points | Downsampled points |
| --- | --- | --- | ---: | ---: | ---: |
| 2026-10-01 | Unfiltered semantic mapping | TUM ground truth | 55 | 245,914 | 69,527 |
| 2026-10-01 | Person-filtered semantic mapping | TUM ground truth | 55 | 177,824 | 44,550 |
| 2026-10-19 | Unfiltered semantic mapping | ORB-SLAM3 estimate | 56 | 251,323 | 119,869 |
| 2026-10-19 | Person-filtered semantic mapping | ORB-SLAM3 estimate | 56 | 181,231 | 94,213 |

The earlier ground-truth-pose pair contains 319 detection observations, including 71 person and 248 static observations. Person filtering excluded 68,090 raw points, or 27.69%.

The estimated-pose pair uses the same camera trajectory and contains 328 observations, including 73 person and 255 static observations. Mean detection confidence is 0.715637. Person filtering excluded 70,092 raw points, or 27.89%. These counts aggregate observations across frames.

The original ORB-SLAM3 trajectory matched 826 TUM ground-truth poses within a 0.03 s tolerance. Rigidly aligned ATE RMSE was 0.583068 m, with mean 0.512931 m, median 0.447341 m, and maximum 1.178976 m. A separate BGR setting run matched 826 poses and gave 0.764347 m ATE RMSE. The comparison comprises one run per setting.

Matched-axis map previews and the trajectory comparison are published in `docs/images`. Compact summaries are in `docs/results/orbslam3_trajectory_metrics.json`, `orbslam3_bgr_sensitivity_metrics.json`, and `orbslam3_semantic_map_summary.json`. The screen-recorded benchmark demonstration is available through the existing `demo-2026-10` release.

## Preliminary static-observation consistency

The October 19 same-class spatial clustering used a 0.6 m assignment radius and a minimum of three observations per reported cluster. It grouped 244 of 255 static observations into 13 repeated clusters, with an observation-weighted mean distance to cluster centroid of 0.206231 m.

Representative clusters include TV observations with mean deviations of 0.205 m and 0.184 m, chair observations with deviations of 0.226 m and 0.308 m, and keyboard observations with a deviation of 0.225 m. Cluster association depends on the threshold and estimated camera poses. Physical object identities and 3D landmark accuracy require independent validation.

## Live indoor perception and dual recording

November 11 saved sessions include Nano, unfiltered Small, indoor-filtered Small, and a Small dual recorder. The working model selected for continued live perception is YOLO26s-seg.

The indoor allowlist contains person, backpack, bottle, chair, TV, laptop, mouse, keyboard, and book. Camera scripts save annotated MP4s, detection snapshots, individual object crops, and CSV logs. The dual recorder also saves original frames in a raw MP4 from the same loop.

Six saved sessions contain 636 snapshots and 2,057 detection observations. The November 11 20:04 dual recording contains 77 snapshots and 323 observations, with 77.2 s nominal raw and annotated videos.

The committed `docs/results/live_perception_summary.json` and session CSVs identify the recordings, sampled detection counts, source hashes, and audit environment. Counts describe saved frame observations. A video encoded at nominal 10 FPS can contain repeated frames added to match recording time.

## Shared-frame indoor comparison

`compare_indoor_detection.py` was run on eight raw-video frames at 10 s intervals from the November 11 dual recording. Each input was processed with unrestricted classes and the nine-class indoor allowlist, using the same YOLO26s-seg model, confidence 0.35, and inference size 640.

Both modes produced the same class lists and 31 observations in total. The result establishes that these sampled predictions already belonged to the allowlist. Detection precision, recall, and mask accuracy still require labels. The saved manual-label file contains one TV bounding box.

Evidence is committed as `docs/results/indoor_detection_comparison.csv`, `evaluation_frame_manifest.csv`, and `manual_labels_partial.csv`. Reproduction commands are in [the perception guide](live_perception.md).

## Person masks and OpenCV ORB

A saved check used 20 indoor frames and YOLO26s-seg person masks at confidence 0.20, inference size 640, full-size output masks, and a 9 by 9 dilation kernel. OpenCV ORB requested up to 1,200 features per frame.

Three frames contained predicted people. Across those predicted excluded regions, 2,209 unmasked keypoints became zero after supplying the allowed mask to OpenCV ORB. Two frames retained zero keypoints after masking.

This measures exclusion relative to the predicted masks. Ground-truth person boundaries and subsequent SLAM tracking performance were not measured in this check. The per-frame results are committed in `docs/results/opencv_person_mask_results.csv`. The original ORB baseline and representative visual evidence are also included.

## Live monocular ORB-SLAM3 extension

The November 28 local source extends ORB-SLAM3 with an allowed-feature mask passed through System, Tracking, Frame, and ORBextractor. The Python bridge reads an Android color stream, runs YOLO26s-seg, builds a person-only exclusion mask with 9 by 9 dilation, and sends the original 960 by 540 BGR frame and binary allowed mask to a C++ receiver.

The saved prototype records YOLO output, a masked-input visualization, current-frame ORB tracking, and the Pangolin sparse map viewer. It exports 50 monocular keyframe poses with timestamps spanning approximately 78.7 s. The camera intrinsics are preliminary and monocular scale is unconstrained by a depth sensor. Independent live-camera ground truth remains unavailable.

A repeatable synthetic C++ extractor check used a textured 640 by 480 image with half the image excluded. It produced 1,203 keypoints without a mask, of which 585 lay in the excluded half. With the mask, 618 keypoints remained and zero lay in the excluded half.

The saved Python recordings each contain 1,281 frames, and the C++ recordings each contain 622 frames, all nominally encoded at 10 FPS. They were written by independent loops. The representative views and existing presentation composite show session progress. The tracking recordings show resets and fragmented maps, so calibrated tracking performance and recovery remain open validation work.

The version-pinned patch, live receiver, launcher, camera settings, and extractor test are included in `live_demo`. Build and run instructions are in [the live monocular guide](live_monocular_demo.md), and measured media metadata is in `docs/results/live_monocular_run_summary.json`.

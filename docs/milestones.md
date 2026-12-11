# Implementation milestones

Current status is based on local source and saved outputs audited on 11 December 2026.

| Milestone | State | Evidence |
| --- | --- | --- |
| Repository and reproducibility | Implemented | Python package, tests, configuration, GitHub Actions, and pinned C++ patch |
| RGB-D ingestion | Implemented | TUM timestamp association, calibrated RGB-D settings, and pose loading |
| Object perception | Implemented | YOLO segmentation, frame previews, detection CSVs, and crops |
| Ground-truth-pose semantic mapping | Evaluated baseline | 55 frames, filtered/unfiltered maps, and observation statistics |
| Estimated-pose semantic mapping | Evaluated baseline | ORB-SLAM3 trajectory, 56-frame maps, 0.583068 m ATE RMSE, and published figures |
| Static-observation consistency | Preliminary analysis | 244 observations in 13 same-class spatial clusters, 0.206231 m weighted deviation |
| Live Android-camera perception | Demonstrated | YOLO26s-seg indoor recording, snapshots, crops, and saved logs |
| Paired raw and annotated recording | Implemented | November 11 dual recorder and raw-video analysis |
| Indoor class comparison | Sampled engineering check | Eight shared frames with identical unrestricted/filtered class lists |
| Person-mask feature exclusion | Checked | OpenCV ORB on 20 frames and a synthetic C++ ORB-SLAM3 extractor test |
| Live masked monocular SLAM | Demonstrated | Android stream, mask-aware C++ receiver, feature viewer, sparse-map videos, and keyframe output |

## Current software delivery

The repository includes the semantic RGB-D package, portable camera recording and analysis entry points, the live monocular bridge and receiver, a patch against the recorded ORB-SLAM3 revision, build instructions, compact result files, and representative images.

Large datasets, model weights, native build outputs, full trajectories, and original camera recordings are kept in local experiment storage. The existing dataset and live demonstration videos are linked from the README.

## Remaining validation

1. Measure the phone camera intrinsics for its actual stream size.
2. Expand manual labels enough to evaluate indoor detection and person-mask quality.
3. Measure masked and unmasked SLAM on the same sequence with suitable trajectory ground truth.
4. Record shared timestamps across the Python and C++ outputs, and measure end-to-end processing latency.
5. Test tracking recovery when person masks remove most usable image features.
6. Strengthen object association and evaluate more indoor sequences.

## Future hardware and robotics work

ROS 2, Gazebo, live RGB-D hardware, and a physical mobile robot are future integrations. The present live source uses a handheld monocular Android camera.

The [experiment log](experiment_log.md) records the measured results. The [live perception guide](live_perception.md) and [monocular SLAM guide](live_monocular_demo.md) describe the current entry points.

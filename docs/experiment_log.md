# Experiment Log

| Date | Experiment | Pose source | Dynamic filter | Dataset | Map points | Notes |
|---|---|---|---|---|---:|---|
| 2026-10-01 | Ground-truth semantic map baseline (frame step 15) | TUM ground truth | Off | fr3/walking_xyz | 69,527 | 245,914 raw points; 319 semantic observations; 55 processed frames. |
| 2026-10-01 | Ground-truth filtered semantic map (frame step 15) | TUM ground truth | Person | fr3/walking_xyz | 44,550 | 177,824 raw points; 319 semantic observations; 71 person observations; 248 static observations; 27.69% raw-point reduction vs. unfiltered. |
| 2026-10-19 | Local ORB-SLAM3 RGB-D baseline | Estimated RGB-D poses | N/A | fr3/walking_xyz | N/A | Windows 11 WSL2; 826 timestamp-matched poses; rigid-aligned ATE RMSE 0.583068 m, mean 0.512931 m, median 0.447341 m, max 1.178976 m. |
| 2026-10-19 | Local SLAM-pose semantic map (frame step 15) | ORB-SLAM3 estimated poses | Off | fr3/walking_xyz | 119,869 | 251,323 raw points; 328 semantic observations; 56 processed frames; 73 person observations and 255 static observations. |
| 2026-10-19 | Local SLAM-pose filtered semantic map (frame step 15) | ORB-SLAM3 estimated poses | Person | fr3/walking_xyz | 94,213 | 181,231 raw points; same 56 frames and 328 observations; 70,092 raw points excluded (27.89% vs. unfiltered). |

### Provenance and limitations

The October 19 estimated-pose results were run locally on Ubuntu 22.04 in WSL2 and reported via terminal screenshots. The saved PLY files, model weights, full trajectories and raw per-frame result files remain on the local machine. Compact machine-readable summaries are committed under `docs/results/`. The three final estimated-pose visualization PNGs are now present in `docs/images/`, and the demonstration video is published as a GitHub Release asset.

Point-count reduction measures dynamic-mask exclusion, **not** an improvement in pose-estimation accuracy or ground-truth map fidelity. The ORB-SLAM3 baseline has substantial ATE error. Before comparing SLAM-pose and ground-truth-pose maps spatially, align their coordinate frames and use comparable frame selection. Static-object viewpoint consistency was evaluated locally on 2026-10-19. Matched-axis estimated-pose preview images and trajectory plots remain pending.

### Qualitative review of the estimated-pose maps (2026-10-19)

Local preview images (`unfiltered_preview.png`, `filtered_preview.png`) were generated and reviewed. Both World X-Z projections show a dense reconstructed central region, with scattered background/outlier points. The person-filtered map retains much of the main geometry while reducing some lower-central structures. The individual plot autoscaling differs, so the previews are not yet a pixel-aligned qualitative comparison. The images do not independently establish better geometric accuracy, and the earlier trajectory ATE error remains a limitation. The matched-axis preview PNGs were generated locally; their upload to the repository is still pending.

Matched-axis estimated-pose map previews and the trajectory visualization were generated locally and uploaded to `docs/images/` on 2026-10-21. The README now embeds the three figures and links to the demonstration release.

### Preliminary static-observation consistency (2026-10-19; local)

| Parameter / result | Value |
|---|---:|
| Spatial association method | Greedy same-class nearest cluster |
| Assignment radius | 0.6 m |
| Minimum observations per reported cluster | 3 |
| Static-class observations | 255 |
| Repeated clusters | 13 |
| Observations in repeated clusters | 244 (95.7%) |
| Observation-weighted mean cluster-centroid distance | 0.206231 m |

Representative clusters: TV (46 observations, 0.205 m mean deviation); TV (45, 0.184 m); chair (34, 0.226 m); chair (27, 0.308 m); keyboard (25, 0.225 m). These are spatially associated observations, **not independently validated object identities**. The statistics do not measure camera trajectory error or true 3D landmark accuracy, and the 0.6 m clustering threshold affects the output. Values were calculated locally using `tools/analyze_viewpoint_consistency.py` and shared via the saved JSON / terminal output; A compact summary has been committed as `docs/results/viewpoint_consistency_summary.json`; the full per-cluster JSON remains local.


### Live monocular masking extension (28 November 2026; after classroom dataset presentation)

The original classroom performance figures are from the recorded TUM RGB-D sequence, **not** this later live test. The live Android IP Webcam + YOLO26s-seg + custom C++ ORB-SLAM3 project runs at 960 × 540 and records separate YOLO, masked-input, ORB tracked-frame and 3D map videos. The demo uses a preliminary pinhole camera model, has no independent live-camera trajectory ground truth, and has not been used to report live ATE/RMSE.

A repeatable synthetic extractor check used 1,203 features on an unmasked textured image (585 in the forbidden half), versus 618 with the mask and **zero** remaining in the forbidden half. This verifies the masking behavior but does not quantify tracking improvement. The available final live session contains 1,281 encoded YOLO frames and 1,281 SLAM-input-preview frames, versus 622 recorded frames in each C++ viewer video, all nominally written at 10 FPS. These unequal counts reflect unsynchronized recording paths; presentation retiming must not be interpreted as actual time synchronization. The earlier TUM map/ATE results remain unchanged.

Implementation/run instructions: [live_monocular_demo.md](live_monocular_demo.md). The full modified C++ ORB-SLAM3 fork is still pending publication. 

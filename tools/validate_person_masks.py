from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO


def count_masked_keypoints(keypoints, mask: np.ndarray) -> int:
    height, width = mask.shape
    count = 0
    for keypoint in keypoints:
        x = min(width - 1, max(0, int(keypoint.pt[0])))
        y = min(height - 1, max(0, int(keypoint.pt[1])))
        count += mask[y, x] > 0
    return int(count)


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure OpenCV ORB feature exclusion by predicted person masks.")
    parser.add_argument("--frames", required=True, type=Path, help="Directory containing frame_*.png evaluation images.")
    parser.add_argument("--model", default="yolo26s-seg.pt")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    frames = sorted(args.frames.glob("frame_*.png"))
    if not frames:
        parser.error("No frame_*.png images were found.")

    args.output.mkdir(parents=True, exist_ok=True)
    model = YOLO(args.model)
    orb = cv2.ORB_create(nfeatures=1200)
    device = 0 if torch.cuda.is_available() else "cpu"
    total_person_frames = raw_inside_total = masked_inside_total = 0
    with (args.output / "person_mask_results.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["frame", "persons", "excluded_area_pct", "raw_features", "raw_inside_person", "masked_features", "masked_inside_person"])
        for path in frames:
            frame = cv2.imread(str(path))
            if frame is None:
                raise RuntimeError(f"Could not decode {path.name}.")
            height, width = frame.shape[:2]
            result = model.predict(
                frame,
                classes=[0],
                conf=0.20,
                imgsz=640,
                retina_masks=True,
                device=device,
                verbose=False,
            )[0]
            persons = len(result.boxes) if result.boxes is not None else 0
            mask = np.zeros((height, width), dtype=np.uint8)
            if result.masks is not None:
                for tensor in result.masks.data:
                    instance_mask = tensor.cpu().numpy()
                    if instance_mask.shape != (height, width):
                        instance_mask = cv2.resize(
                            instance_mask, (width, height),
                            interpolation=cv2.INTER_NEAREST,
                        )
                    mask[instance_mask > 0.5] = 255
            excluded = cv2.dilate(mask, np.ones((9, 9), np.uint8))
            allowed = cv2.bitwise_not(excluded)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            before = orb.detect(gray, None)
            after = orb.detect(gray, allowed)
            before_inside = count_masked_keypoints(before, excluded)
            after_inside = count_masked_keypoints(after, excluded)
            excluded_pct = 100 * np.count_nonzero(excluded) / (width * height)
            writer.writerow([
                path.name, persons, round(excluded_pct, 2), len(before),
                before_inside, len(after), after_inside,
            ])
            handle.flush()
            total_person_frames += persons > 0
            raw_inside_total += before_inside
            masked_inside_total += after_inside
            overlay = frame.copy()
            overlay[excluded > 0] = (0, 0, 255)
            overlay = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
            left = cv2.drawKeypoints(overlay, before, None, color=(0, 255, 255))
            right = cv2.drawKeypoints(overlay, after, None, color=(0, 255, 0))
            cv2.putText(
                left, f"BEFORE | Features in person mask: {before_inside}",
                (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2,
            )
            cv2.putText(
                right, f"AFTER | Features in person mask: {after_inside}",
                (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 0), 2,
            )
            if not cv2.imwrite(str(args.output / f"compare_{path.stem}.jpg"), np.hstack((left, right))):
                raise RuntimeError(f"Could not save the comparison for {path.name}.")
            if not cv2.imwrite(str(args.output / f"mask_{path.stem}.png"), excluded):
                raise RuntimeError(f"Could not save the mask for {path.name}.")
            print(f"{path.name}: persons={persons}, before_inside={before_inside}, after_inside={after_inside}")

    print("Processed frames:", len(frames))
    print("Frames with person predictions:", total_person_frames)
    print("Raw keypoints in excluded regions:", raw_inside_total)
    print("Masked keypoints in excluded regions:", masked_inside_total)
    print("Results:", args.output)


if __name__ == "__main__":
    main()

"""Stream YOLO26s person masks and matching camera frames into patched ORB-SLAM3."""

import os
import struct
import subprocess
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO


def main():
    root = Path(os.environ.get(
        "ORB_SLAM3_MASK_ROOT",
        str(Path.home() / "slam_data/ORB_SLAM3_person_mask_dev"),
    )).expanduser().resolve()
    camera = os.environ.get("IP_WEBCAM_URL")
    model_path = Path(os.environ.get(
        "YOLO_SEG_MODEL",
        str(Path.home() / "slam_data/model_comparison/yolo26s-seg.pt"),
    )).expanduser().resolve()
    executable = Path(os.environ.get(
        "ORB_SLAM3_MASK_EXE",
        str(root / "build_person_mask/bin/live_masked_mono"),
    )).expanduser().resolve()
    config = Path(os.environ.get(
        "ORB_SLAM3_MASK_CONFIG",
        str(Path(__file__).resolve().with_name("phone_mono_preliminary.yaml")),
    )).expanduser().resolve()
    vocabulary = root / "Vocabulary/ORBvoc.txt"

    if not camera:
        raise SystemExit("Set IP_WEBCAM_URL to the Android IP Webcam /video URL.")
    for item in (model_path, executable, vocabulary, config):
        if not item.is_file():
            raise SystemExit(f"Missing required file: {item}")

    session_name = datetime.now().strftime("session_%Y%m%d_%H%M%S_%f")
    output = Path(os.environ.get(
        "SLAM_OUTPUT_DIR", str(root / "person_mask_tests" / session_name),
    )).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    recording_names = (
        "live_yolo_detection.mp4", "live_slam_input_preview.mp4",
        "live_orbslam_tracking.mp4", "live_orbslam_3d_map.mp4",
        "live_keyframes_tum.txt",
    )
    for name in recording_names:
        if (output / name).exists():
            raise SystemExit(f"Output already exists: {output / name}")

    print("Loading YOLO26s-seg...", flush=True)
    model = YOLO(str(model_path))
    print("Connecting to Android camera...", flush=True)
    capture = cv2.VideoCapture(camera)
    writers = []
    slam = None
    count = 0

    try:
        if not capture.isOpened():
            raise RuntimeError("CAMERA CONNECTION FAILED")
        for name in recording_names[:2]:
            writer = cv2.VideoWriter(
                str(output / name), cv2.VideoWriter_fourcc(*"mp4v"),
                10.0, (960, 540),
            )
            writers.append(writer)
            if not writer.isOpened():
                raise RuntimeError(f"VIDEO WRITER FAILED: {name}")

        process_environment = os.environ.copy()
        process_environment["SLAM_OUTPUT_DIR"] = str(output)
        print("Starting C++ ORB-SLAM3...", flush=True)
        slam = subprocess.Popen(
            [str(executable), str(vocabulary), str(config)],
            cwd=str(root), stdin=subprocess.PIPE, bufsize=0,
            env=process_environment,
        )
        start = time.monotonic()
        kernel = np.ones((9, 9), dtype=np.uint8)
        slam_alive = True
        window_name = "LIVE YOLO + PERSON-FILTERED SLAM"

        while True:
            ok, frame = capture.read()
            if not ok or frame is None:
                print("Camera disconnected; reconnecting...", flush=True)
                capture.release()
                time.sleep(1)
                capture = cv2.VideoCapture(camera)
                continue

            frame = cv2.resize(frame, (960, 540), interpolation=cv2.INTER_AREA)
            frame = np.ascontiguousarray(frame)
            result = model.predict(
                frame, imgsz=640, conf=0.20, retina_masks=True,
                device=0, verbose=False,
            )[0]
            person_mask = np.zeros((540, 960), dtype=np.uint8)
            person_count = 0
            if result.boxes is not None:
                classes = result.boxes.cls.cpu().numpy().astype(int)
                for index, class_id in enumerate(classes):
                    if class_id != 0:
                        continue
                    person_count += 1
                    if result.masks is None:
                        continue
                    mask = result.masks.data[index].cpu().numpy()
                    if mask.shape != person_mask.shape:
                        mask = cv2.resize(
                            mask, (960, 540), interpolation=cv2.INTER_NEAREST,
                        )
                    person_mask[mask > 0.5] = 255

            person_mask = cv2.dilate(person_mask, kernel)
            allowed_mask = cv2.bitwise_not(person_mask)
            timestamp = time.monotonic() - start
            if slam_alive:
                if slam.poll() is not None:
                    slam_alive = False
                    print("ORB-SLAM3 stopped; YOLO preview remains open.")
                else:
                    packet = (
                        struct.pack("<dii", timestamp, 960, 540)
                        + frame.tobytes() + allowed_mask.tobytes()
                    )
                    try:
                        view = memoryview(packet)
                        while view:
                            written = slam.stdin.write(view)
                            if not written:
                                raise BrokenPipeError("Receiver closed the input pipe")
                            view = view[written:]
                    except (BrokenPipeError, OSError):
                        slam_alive = False
                        print("ORB-SLAM3 disconnected; YOLO preview remains open.")

            annotated = result.plot()
            excluded = int(np.count_nonzero(person_mask))
            cv2.putText(
                annotated,
                f"Person filtered: {person_count} | Excluded pixels: {excluded}",
                (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2,
            )
            filtered_view = frame.copy()
            filtered_view[person_mask > 0] = (0, 0, 0)
            cv2.putText(
                filtered_view, "SLAM INPUT - PEOPLE EXCLUDED",
                (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2,
            )
            cv2.imshow(window_name, np.hstack((annotated, filtered_view)))
            writers[0].write(annotated)
            writers[1].write(filtered_view)
            cv2.imwrite(str(output / "latest_allowed_mask.png"), allowed_mask)
            count += 1
            if count % 5 == 0:
                print(
                    f"[LIVE] Frames={count} People={person_count} Excluded={excluded}",
                    flush=True,
                )
            if ((cv2.waitKey(1) & 0xFF) in (ord("q"), 27)
                    or cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) < 1):
                print("Live demonstration stopped by user.")
                break

    except KeyboardInterrupt:
        print("Stopping live test...")
    finally:
        capture.release()
        for writer in writers:
            writer.release()
        cv2.destroyAllWindows()
        if slam is not None:
            if slam.stdin is not None:
                try:
                    slam.stdin.close()
                except OSError:
                    pass
            try:
                return_code = slam.wait(timeout=30)
                print("SLAM exit code:", return_code)
            except subprocess.TimeoutExpired:
                print("SLAM shutdown timed out; stopping receiver.")
                slam.terminate()
                try:
                    slam.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    slam.kill()
                    slam.wait()

    print("Frames processed:", count)
    print("Session output:", output)


if __name__ == "__main__":
    main()

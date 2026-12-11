"""Live Android IP Webcam -> YOLO segmentation -> masked C++ ORB-SLAM3.
Requires the separately patched ORB_SLAM3_person_mask_dev source/build.
Camera IP is intentionally configurable rather than a saved private address.
"""
import cv2
import numpy as np
import os
import subprocess
import struct
import time
from pathlib import Path
from ultralytics import YOLO

ROOT = Path(os.environ.get("ORB_SLAM3_MASK_ROOT", str(Path.home() / "slam_data/ORB_SLAM3_person_mask_dev")))
OUT = ROOT / "person_mask_tests"
OUT.mkdir(exist_ok=True, parents=True)

CAMERA = os.environ.get("IP_WEBCAM_URL", "http://PHONE_IP:8080/video")
MODEL = Path(os.environ.get("YOLO_SEG_MODEL", str(Path.home() / "slam_data/model_comparison/yolo26s-seg.pt")))
SLAM_EXE = ROOT / "Examples_old/Stereo-Inertial/live_masked_mono"
VOCAB = ROOT / "Vocabulary/ORBvoc.txt"
CONFIG = OUT / "phone_mono_preliminary.yaml"

for item in (MODEL, SLAM_EXE, VOCAB, CONFIG):
    if not item.is_file():
        raise SystemExit(f"Missing required file: {item}")

if "PHONE_IP" in CAMERA:
    raise SystemExit("Set IP_WEBCAM_URL to your current Android IP Webcam /video URL.")

print("Loading YOLO26s-seg...", flush=True)
model = YOLO(str(MODEL))
print("Connecting to Android camera...", flush=True)
cap = cv2.VideoCapture(CAMERA)
if not cap.isOpened():
    raise SystemExit("CAMERA CONNECTION FAILED")

def open_writer(name):
    out = cv2.VideoWriter(
        str(OUT / name), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (960, 540))
    if not out.isOpened():
        raise RuntimeError(f"VIDEO WRITER FAILED: {name}")
    return out

writer = open_writer("live_yolo_detection.mp4")
slam_input_writer = open_writer("live_slam_input_preview.mp4")
print("Starting real C++ ORB-SLAM3...", flush=True)
slam = subprocess.Popen([str(SLAM_EXE), str(VOCAB), str(CONFIG)],
                        cwd=str(ROOT), stdin=subprocess.PIPE, bufsize=0)

count = 0
slam_alive = True
start = time.monotonic()
kernel = np.ones((9, 9), dtype=np.uint8)

try:
    while True:
        ok, frame = cap.read()
        if not ok or frame is None:
            print("Camera disconnected; reconnecting...", flush=True)
            cap.release()
            time.sleep(1)
            cap = cv2.VideoCapture(CAMERA)
            continue

        frame = cv2.resize(frame, (960, 540), interpolation=cv2.INTER_AREA)
        frame = np.ascontiguousarray(frame)
        result = model.predict(frame, imgsz=640, conf=0.20, retina_masks=True,
                               device=0, verbose=False)[0]
        person_mask = np.zeros((540, 960), dtype=np.uint8)
        person_count = 0

        if result.boxes is not None:
            classes = result.boxes.cls.cpu().numpy().astype(int)
            for j, class_id in enumerate(classes):
                if class_id != 0:
                    continue
                person_count += 1
                if result.masks is None:
                    continue
                mask = result.masks.data[j].cpu().numpy()
                if mask.shape != (540, 960):
                    mask = cv2.resize(mask, (960, 540),
                                      interpolation=cv2.INTER_NEAREST)
                person_mask[mask > 0.5] = 255

        person_mask = cv2.dilate(person_mask, kernel)
        allowed_mask = cv2.bitwise_not(person_mask)
        timestamp = time.monotonic() - start
        packet_header = struct.pack("<dii", timestamp, 960, 540)

        if slam_alive:
            if slam.poll() is not None:
                slam_alive = False
                print("ORB-SLAM3 stopped; YOLO preview remains open.")
            else:
                try:
                    slam.stdin.write(packet_header)
                    slam.stdin.write(frame.tobytes())
                    slam.stdin.write(allowed_mask.tobytes())
                except (BrokenPipeError, OSError):
                    slam_alive = False
                    print("ORB-SLAM3 disconnected; YOLO preview remains open.")

        annotated = result.plot()
        excluded = int(np.count_nonzero(person_mask))
        cv2.putText(
            annotated,
            f"Person filtered: {person_count} | Excluded pixels: {excluded}",
            (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        filtered_view = frame.copy()
        filtered_view[person_mask > 0] = (0, 0, 0)
        cv2.putText(filtered_view, "SLAM INPUT - PEOPLE EXCLUDED",
                    (15, 35), cv2.FONT_HERSHEY_SIMPLEX,
                    0.65, (0, 255, 255), 2)
        display = np.hstack((annotated, filtered_view))
        cv2.imshow("LIVE YOLO + PERSON-FILTERED SLAM", display)
        writer.write(annotated)
        slam_input_writer.write(filtered_view)

        if ((cv2.waitKey(1) & 0xFF) in (ord("q"), 27) or
                cv2.getWindowProperty("LIVE YOLO + PERSON-FILTERED SLAM",
                                      cv2.WND_PROP_VISIBLE) < 1):
            print("Live demonstration stopped by user.")
            break

        count += 1
        if count % 5 == 0:
            print(f"[LIVE] Frames={count} People={person_count} "
                  f"Excluded={excluded}", flush=True)
        cv2.imwrite(str(OUT / "latest_allowed_mask.png"), allowed_mask)

except KeyboardInterrupt:
    print("Stopping live test...")
finally:
    cap.release()
    writer.release()
    slam_input_writer.release()
    cv2.destroyAllWindows()
    if slam.stdin is not None:
        try:
            slam.stdin.close()
        except OSError:
            pass
    try:
        returncode = slam.wait(timeout=30)
        print("SLAM exit code:", returncode)
    except subprocess.TimeoutExpired:
        print("SLAM shutdown timed out; stopping receiver.")
        slam.terminate()
        try:
            slam.wait(timeout=5)
        except subprocess.TimeoutExpired:
            slam.kill()
            slam.wait()

print("===== FULL SYSTEM TEST =====")
print("Frames processed:", count)
print("YOLO video:", OUT / "live_yolo_detection.mp4")
print("Allowed mask:", OUT / "latest_allowed_mask.png")
print("TEST FINISHED")

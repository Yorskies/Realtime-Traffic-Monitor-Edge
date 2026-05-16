import os
import time
from typing import Tuple

import cv2

from config import CONFIG
from .model_adapter import YoloPTAdapter
from .state import STATE
from .density import BBox

# Folder untuk menyimpan snapshot
SNAPSHOT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "static", "snapshots")
)
os.makedirs(SNAPSHOT_DIR, exist_ok=True)


def parse_roi(roi_list, frame_shape) -> BBox:
    h, w = frame_shape[:2]
    if roi_list and len(roi_list) == 4:
        return tuple(roi_list)  # type: ignore
    # default full frame
    return (0, 0, w, h)


def save_snapshot(frame, cam_id: str, roi_box: BBox, result: dict) -> None:
    """
    Gambar bounding box, ROI, status di atas frame lalu simpan sebagai JPEG
    ke static/snapshots/<cam_id>.jpg
    """
    annotated = frame.copy()

    # Gambar ROI
    cv2.rectangle(
        annotated,
        (roi_box[0], roi_box[1]),
        (roi_box[2], roi_box[3]),
        (255, 255, 0),
        2,
    )

    # Gambar bounding boxes
    for det in result.get("detections", []):
        x1, y1, x2, y2 = map(int, det["box"])
        class_name = det["class_name"]
        score = det["score"]
        is_vehicle = det["is_vehicle"]

        color = (0, 255, 0) if is_vehicle else (255, 0, 0)
        label = f"{class_name} {score:.2f}"

        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            annotated,
            label,
            (x1, max(y1 - 5, 0)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            1,
            cv2.LINE_AA,
        )

    # Overlay teks status & kepadatan
    density_pct = result.get("density_percentage", 0.0)
    total_vehicles = result.get("total_vehicles", 0)
    status = result.get("status", "UNKNOWN")

    lines = [
        f"Status: {status}",
        f"Kepadatan: {density_pct:.1f} %",
        f"Kendaraan: {total_vehicles}",
    ]

    y0 = 25
    for line in lines:
        cv2.putText(
            annotated,
            line,
            (10, y0),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        y0 += 25

    out_path = os.path.join(SNAPSHOT_DIR, f"{cam_id}.jpg")
    cv2.imwrite(out_path, annotated, [cv2.IMWRITE_JPEG_QUALITY, 80])


def camera_worker(cam_conf) -> None:
    print(f"[CAM] Start worker for {cam_conf.id} -> {cam_conf.stream_url}")
    cap = cv2.VideoCapture(cam_conf.stream_url)
    if not cap.isOpened():
        print(f"[CAM] Gagal buka stream: {cam_conf.id}")
        return

    model = YoloPTAdapter(
        model_path=CONFIG.model_path,
        conf_threshold=CONFIG.conf_threshold,
        density_low=CONFIG.density_low,
        density_medium=CONFIG.density_medium,
    )

    delay = 1.0 / CONFIG.target_fps if CONFIG.target_fps > 0 else 1.0

    while True:
        t0 = time.time()
        ret, frame = cap.read()
        if not ret or frame is None:
            print(f"[CAM] {cam_conf.id} gagal baca frame, retry...")
            time.sleep(0.5)
            continue

        roi_box = parse_roi(cam_conf.roi, frame.shape)
        result = model.infer(frame, roi_box)

        STATE.update(cam_conf.id, {
            "camera_id": cam_conf.id,
            "camera_name": cam_conf.name,
            **result,
        })

        # simpan snapshot beranotasi
        save_snapshot(frame, cam_conf.id, roi_box, result)

        # atur sampling
        t1 = time.time()
        sleep_time = delay - (t1 - t0)
        if sleep_time > 0:
            time.sleep(sleep_time)


def start_engine():
    import threading

    threads = []
    for cam in CONFIG.cameras:
        th = threading.Thread(target=camera_worker, args=(cam,), daemon=True)
        th.start()
        threads.append(th)
    print(f"[ENGINE] Started {len(threads)} camera workers.")

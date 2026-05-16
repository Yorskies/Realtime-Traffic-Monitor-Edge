import os
import time
from typing import Tuple, List, Dict

import cv2
import numpy as np
from dotenv import load_dotenv
from ultralytics import YOLO

# ---------- Util kepadatan ----------

BBox = Tuple[float, float, float, float]  # (x1, y1, x2, y2)


def intersection_area(box: BBox, roi: BBox) -> float:
    x1 = max(box[0], roi[0])
    y1 = max(box[1], roi[1])
    x2 = min(box[2], roi[2])
    y2 = min(box[3], roi[3])

    if x2 <= x1 or y2 <= y1:
        return 0.0
    return float((x2 - x1) * (y2 - y1))


def compute_density(vehicle_boxes: List[BBox], roi: BBox) -> Dict:
    roi_area = float((roi[2] - roi[0]) * (roi[3] - roi[1]))
    if roi_area <= 0:
        return {
            "total_vehicles": len(vehicle_boxes),
            "total_vehicle_area": 0.0,
            "density_percentage": 0.0,
        }

    total_vehicle_area = 0.0
    for box in vehicle_boxes:
        total_vehicle_area += intersection_area(box, roi)

    density_pct = (total_vehicle_area / roi_area) * 100.0
    return {
        "total_vehicles": len(vehicle_boxes),
        "total_vehicle_area": total_vehicle_area,
        "density_percentage": density_pct,
    }


def classify_condition(density_pct: float) -> Tuple[str, Tuple[int, int, int]]:
    """
    Mengembalikan (label_kondisi, warna_bgr)

    < 20%  -> AMAN (hijau)
    20–50% -> SEDIKIT PADAT (kuning)
    > 50%  -> MACET (merah)
    """
    if density_pct < 20.0:
        return "AMAN", (0, 200, 0)
    elif density_pct < 50.0:
        return "SEDIKIT PADAT", (0, 255, 255)
    else:
        return "MACET", (0, 0, 255)


# ---------- Helper ----------

def parse_roi(roi_str: str | None, frame_shape) -> BBox:
    h, w = frame_shape[:2]
    if roi_str:
        try:
            parts = [int(v.strip()) for v in roi_str.split(",")]
            if len(parts) == 4:
                return parts[0], parts[1], parts[2], parts[3]
        except Exception:
            pass
    # default: full frame
    return 0, 0, w, h


# ---------- Main ----------

def main():
    load_dotenv()

    model_type = os.getenv("MODEL_TYPE", "pt")
    model_path = os.getenv("MODEL_PATH", "models/yolov8n.pt")
    stream_url = os.getenv("STREAM_URL")
    roi_str = os.getenv("ROI_BOX", None)
    conf_thres = float(os.getenv("CONF_THRESHOLD", "0.4"))

    if not stream_url:
        print("STREAM_URL belum di-set di .env")
        return

    # Kelas COCO kendaraan: car=2, motorcycle=3, bus=5, truck=7
    vehicle_class_ids = {2, 3, 5, 7}

    # Load model (.pt dulu)
    if model_type == "pt":
        print(f"[INFO] Load YOLOv8 PT dari: {model_path}")
        model = YOLO(model_path)
        device = "cpu"  # nanti di OP3 juga CPU
    else:
        print("[WARN] MODEL_TYPE selain 'pt' belum diimplementasi di script ini.")
        return

    print(f"[INFO] Buka stream: {stream_url}")
    cap = cv2.VideoCapture(stream_url)

    if not cap.isOpened():
        print("[ERROR] Gagal membuka stream (cek URL / koneksi / ffmpeg).")
        return

    prev_time = time.time()
    fps = 0.0

    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            print("[WARN] Gagal membaca frame, retry...")
            time.sleep(0.2)
            continue

        # Inisialisasi ROI (berdasarkan ukuran frame)
        roi_box = parse_roi(roi_str, frame.shape)

        # Inferensi YOLO
        results = model.predict(
            source=frame,
            imgsz=640,
            conf=conf_thres,
            device=device,
            verbose=False,
        )

        result = results[0]
        boxes_xyxy = result.boxes.xyxy.cpu().numpy()  # (N,4)
        classes = result.boxes.cls.cpu().numpy().astype(int)
        scores = result.boxes.conf.cpu().numpy()
        names = result.names

        vehicle_boxes: List[BBox] = []

        # Draw bounding boxes
        for box, cls_id, score in zip(boxes_xyxy, classes, scores):
            x1, y1, x2, y2 = box.astype(int).tolist()
            class_name = names[int(cls_id)]
            label = f"{class_name} {score:.2f}"

            if cls_id in vehicle_class_ids:
                color = (0, 255, 0)  # hijau untuk kendaraan
                vehicle_boxes.append((x1, y1, x2, y2))
            else:
                color = (255, 0, 0)  # biru untuk kelas lain

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                frame,
                label,
                (x1, max(y1 - 5, 0)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                1,
                cv2.LINE_AA,
            )

        # Hitung kepadatan di ROI
        density_info = compute_density(vehicle_boxes, roi_box)
        density_pct = density_info["density_percentage"]
        total_vehicles = density_info["total_vehicles"]

        condition_label, condition_color = classify_condition(density_pct)

        # Gambar ROI
        cv2.rectangle(
            frame,
            (roi_box[0], roi_box[1]),
            (roi_box[2], roi_box[3]),
            (255, 255, 0),
            2,
        )

        # Hitung FPS (moving average biar stabil)
        cur_time = time.time()
        fps = 0.9 * fps + 0.1 * (1.0 / (cur_time - prev_time))
        prev_time = cur_time

        # Overlay teks
        overlay_lines = [
            f"FPS: {fps:.1f}",
            f"Kendaraan: {total_vehicles}",
            f"Kepadatan: {density_pct:.1f} %",
        ]
        y0 = 25
        for line in overlay_lines:
            cv2.putText(
                frame,
                line,
                (10, y0),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )
            y0 += 25

        # Overlay status kondisi jalan
        cv2.putText(
            frame,
            f"STATUS: {condition_label}",
            (10, y0 + 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            condition_color,
            3,
            cv2.LINE_AA,
        )

        cv2.imshow("Traffic Density - YOLOv8n (HLS)", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

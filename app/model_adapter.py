from typing import Any, Dict, List, Tuple

from ultralytics import YOLO

from .density import compute_density, classify_condition, BBox

# Kelas COCO kendaraan: car=2, motorcycle=3, bus=5, truck=7
VEHICLE_CLASS_IDS = {2, 3, 5, 7}


class YoloPTAdapter:
    def __init__(
        self,
        model_path: str,
        conf_threshold: float,
        density_low: float,
        density_medium: float,
    ):
        self.model = YOLO(model_path)
        self.conf = conf_threshold
        self.device = "cpu"
        self.density_low = density_low
        self.density_medium = density_medium

    def infer(self, frame, roi_box: BBox) -> Dict[str, Any]:
        results = self.model.predict(
            source=frame,
            imgsz=640,
            conf=self.conf,
            device=self.device,
            verbose=False,
        )
        result = results[0]
        boxes_xyxy = result.boxes.xyxy.cpu().numpy()
        classes = result.boxes.cls.cpu().numpy().astype(int)
        scores = result.boxes.conf.cpu().numpy()
        names = result.names

        vehicle_boxes: List[BBox] = []
        veh_counts: Dict[str, int] = {}
        detections: List[Dict[str, Any]] = []

        for box, cls_id, score in zip(boxes_xyxy, classes, scores):
            x1, y1, x2, y2 = box.tolist()
            cls_name = names[int(cls_id)]
            is_vehicle = cls_id in VEHICLE_CLASS_IDS

            if is_vehicle:
                vehicle_boxes.append((x1, y1, x2, y2))
                veh_counts[cls_name] = veh_counts.get(cls_name, 0) + 1

            detections.append({
                "box": (x1, y1, x2, y2),
                "class_name": cls_name,
                "score": float(score),
                "is_vehicle": is_vehicle,
            })

        density_info = compute_density(vehicle_boxes, roi_box)
        density_pct = density_info["density_percentage"]
        status = classify_condition(
            density_pct,
            low=self.density_low,
            medium=self.density_medium,
        )

        return {
            "vehicle_counts": veh_counts,
            "total_vehicles": density_info["total_vehicles"],
            "density_percentage": density_pct,
            "status": status,
            "roi": {
                "x1": roi_box[0],
                "y1": roi_box[1],
                "x2": roi_box[2],
                "y2": roi_box[3],
            },
            "detections": detections,
        }

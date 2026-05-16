from typing import List, Tuple, Dict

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

    total_vehicle_area = sum(intersection_area(b, roi) for b in vehicle_boxes)
    density_pct = (total_vehicle_area / roi_area) * 100.0

    return {
        "total_vehicles": len(vehicle_boxes),
        "total_vehicle_area": float(total_vehicle_area),
        "density_percentage": float(density_pct),
    }


def classify_condition(density_pct: float, low: float, medium: float) -> str:
    if density_pct < low:
        return "AMAN"
    elif density_pct < medium:
        return "SEDIKIT PADAT"
    else:
        return "MACET"

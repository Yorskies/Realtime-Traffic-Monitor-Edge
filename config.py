import os
import yaml
from dotenv import load_dotenv

load_dotenv()


class CameraConfig:
    def __init__(self, cam_dict):
        self.id = cam_dict["id"]
        self.name = cam_dict["name"]
        self.stream_url = cam_dict["stream_url"]
        self.roi = cam_dict.get("roi")  # [x1, y1, x2, y2] atau None


class AppConfig:
    def __init__(self):
        self.model_type = os.getenv("MODEL_TYPE", "pt")
        self.model_path = os.getenv("MODEL_PATH", "models/yolov8n.pt")
        self.conf_threshold = float(os.getenv("CONF_THRESHOLD", "0.4"))
        self.density_low = float(os.getenv("DENSITY_LOW", "20"))
        self.density_medium = float(os.getenv("DENSITY_MEDIUM", "50"))
        self.target_fps = float(os.getenv("TARGET_FPS", "1"))
        self.host = os.getenv("HOST", "0.0.0.0")
        self.port = int(os.getenv("PORT", "5000"))

        with open("cameras.yaml", "r") as f:
            data = yaml.safe_load(f)
        self.cameras = [CameraConfig(c) for c in data["cameras"]]


CONFIG = AppConfig()
